"""
Telegram Bot Interface - Orchestrator Agent Frontend
Execution Layer - DOE Telegram Interface Implementation

Implements directive 07_telegram_interface.md:
- Authentication via ALLOWED_USER_ID
- Command atomicity (routes to execution scripts)
- Async feedback with subprocess streaming
- Emergency halt (/stop command)
- Menu-driven interaction with inline keyboards

Usage:
    python telegram_bot.py              # Run the bot
    python telegram_bot.py --test       # Test configuration
"""

import os
import sys
import asyncio
import subprocess
import threading
import signal
import json
import io
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum

# Fix Windows console encoding for emoji support (only once)
if sys.platform == 'win32' and not os.environ.get('_ENCODING_FIXED'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        os.environ['_ENCODING_FIXED'] = '1'
    except (AttributeError, io.UnsupportedOperation):
        pass  # Not supported in this Python version

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

# Telegram imports
try:
    from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.ext import (
        Application,
        CommandHandler,
        CallbackQueryHandler,
        ContextTypes,
        MessageHandler,
        filters
    )
    import nest_asyncio
    nest_asyncio.apply()
except ImportError as e:
    print("[ERROR] Missing dependencies. Run: pip install python-telegram-bot nest_asyncio")
    print(f"Details: {e}")
    sys.exit(1)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# =============================================================================
# CONFIGURATION
# =============================================================================

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_USER_ID = os.getenv("ALLOWED_USER_ID")  # Admin user (original owner)
EXECUTION_DIR = Path(__file__).parent
BASE_DIR = Path(__file__).parent.parent

# Import user profile manager
from user_profiles import UserProfileManager, UserProfile
profile_manager = UserProfileManager()


class BotState(Enum):
    """Bot context states."""
    IDLE = "idle"
    SEARCHING = "searching"
    EXTRACTING = "extracting"
    SENDING = "sending"
    AWAITING_INPUT = "awaiting_input"


class ProcessManager:
    """Manages running subprocesses for emergency halt capability."""
    
    def __init__(self):
        self.current_process: Optional[subprocess.Popen] = None
        self.process_lock = threading.Lock()
        self.output_buffer: list = []
        self.is_running = False
    
    def start_process(self, command: list, cwd: Path = None) -> bool:
        """Start a new subprocess."""
        with self.process_lock:
            if self.is_running:
                return False
            
            self.output_buffer = []
            self.is_running = True
            
            try:
                self.current_process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    cwd=cwd or EXECUTION_DIR,
                    text=True,
                    encoding='utf-8',
                    errors='replace',
                    bufsize=1,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
                )
                return True
            except Exception as e:
                self.is_running = False
                logger.error(f"Failed to start process: {e}")
                return False
    
    def read_output(self) -> str:
        """Read accumulated output from subprocess."""
        with self.process_lock:
            if self.current_process and self.current_process.stdout:
                try:
                    # Non-blocking read
                    while True:
                        line = self.current_process.stdout.readline()
                        if not line:
                            break
                        self.output_buffer.append(line.strip())
                except:
                    pass
            
            output = "\n".join(self.output_buffer[-50:])  # Last 50 lines
            return output
    
    def wait_and_get_output(self, timeout: int = 300) -> tuple[int, str]:
        """Wait for process to complete and return output."""
        with self.process_lock:
            proc = self.current_process
        
        if not proc:
            return -1, "No process running"
        
        try:
            stdout, _ = proc.communicate(timeout=timeout)
            returncode = proc.returncode
            
            with self.process_lock:
                self.is_running = False
                self.current_process = None
            
            return returncode, stdout or "\n".join(self.output_buffer)
        except subprocess.TimeoutExpired:
            self.stop_process()
            return -1, "Process timed out"
        except Exception as e:
            return -1, f"Error: {e}"
    
    def stop_process(self) -> bool:
        """Emergency halt - terminate running subprocess."""
        with self.process_lock:
            if not self.current_process or not self.is_running:
                return False
            
            try:
                if sys.platform == 'win32':
                    self.current_process.send_signal(signal.CTRL_BREAK_EVENT)
                else:
                    self.current_process.terminate()
                
                self.current_process.wait(timeout=5)
            except:
                self.current_process.kill()
            
            self.is_running = False
            self.current_process = None
            return True
    
    def get_status(self) -> Dict[str, Any]:
        """Get current process status."""
        with self.process_lock:
            return {
                "is_running": self.is_running,
                "has_process": self.current_process is not None,
                "output_lines": len(self.output_buffer)
            }


# Global instances
process_manager = ProcessManager()


class BotContext:
    """Manages bot conversation context."""
    
    def __init__(self):
        self.state = BotState.IDLE
        self.last_action: Optional[str] = None
        self.last_result: Optional[Dict] = None
        self.pending_input_type: Optional[str] = None
    
    def set_state(self, state: BotState, action: str = None):
        self.state = state
        self.last_action = action or self.last_action
    
    def set_result(self, result: Dict):
        self.last_result = result
    
    def reset(self):
        self.state = BotState.IDLE
        self.pending_input_type = None


# Per-user context storage
user_contexts: Dict[int, BotContext] = {}


def get_user_context(user_id: int) -> BotContext:
    """Get or create context for a user."""
    if user_id not in user_contexts:
        user_contexts[user_id] = BotContext()
    return user_contexts[user_id]


# =============================================================================
# AUTHENTICATION HELPERS
# =============================================================================

def is_admin(user_id: int) -> bool:
    """Check if user is the admin."""
    return ADMIN_USER_ID and str(user_id) == str(ADMIN_USER_ID)


def is_authorized(user_id: int) -> bool:
    """Check if user is authorized (admin or approved user)."""
    if is_admin(user_id):
        return True
    return profile_manager.is_user_approved(str(user_id))


def is_registered(user_id: int) -> bool:
    """Check if user is registered (may not be approved yet)."""
    if is_admin(user_id):
        return True
    return profile_manager.user_exists(str(user_id))


def authorized_only(func):
    """Decorator to restrict access to authorized users only."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        user_name = update.effective_user.username or update.effective_user.first_name
        
        # Admin always has access
        if is_admin(user_id):
            return await func(update, context)
        
        # Check if user is approved
        if is_authorized(user_id):
            return await func(update, context)
        
        # Check if registered but not approved
        if is_registered(user_id):
            await update.message.reply_text(
                "⏳ Your account is pending approval.\n\n"
                "Please wait for the admin to approve your registration."
            )
            return
        
        # Not registered - prompt to register
        logger.warning(f"Unauthorized access attempt by {user_name} (ID: {user_id})")
        await update.message.reply_text(
            "👋 Welcome! You need to register to use this bot.\n\n"
            "Use /register to create your profile."
        )
        return
    return wrapper


def authorized_callback(func):
    """Decorator for callback query handlers."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if is_admin(user_id) or is_authorized(user_id):
            return await func(update, context)
        
        logger.warning(f"Unauthorized callback from user ID: {user_id}")
        await update.callback_query.answer("Please register first with /register", show_alert=True)
        return
    return wrapper


def admin_only(func):
    """Decorator for admin-only commands."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not is_admin(user_id):
            await update.message.reply_text("⛔ Admin access required.")
            return
        
        return await func(update, context)
    return wrapper


# =============================================================================
# KEYBOARD MENUS
# =============================================================================

def get_main_menu_keyboard(user_id: int = None) -> InlineKeyboardMarkup:
    """Main menu inline keyboard."""
    keyboard = [
        [
            InlineKeyboardButton("🔍 Find Companies", callback_data="action_find"),
            InlineKeyboardButton("📧 Extract Contacts", callback_data="action_extract")
        ],
        [
            InlineKeyboardButton("📤 Send Emails", callback_data="action_send"),
            InlineKeyboardButton("📊 Status", callback_data="action_status")
        ],
        [
            InlineKeyboardButton("👤 My Profile", callback_data="action_profile"),
            InlineKeyboardButton("⚙️ Settings", callback_data="action_settings")
        ],
        [
            InlineKeyboardButton("⏹️ Stop", callback_data="action_stop"),
            InlineKeyboardButton("❓ Help", callback_data="action_help")
        ]
    ]
    
    # Add admin menu for admin user
    if user_id and is_admin(user_id):
        keyboard.append([InlineKeyboardButton("🔐 Admin Panel", callback_data="action_admin")])
    
    return InlineKeyboardMarkup(keyboard)


def get_profile_keyboard() -> InlineKeyboardMarkup:
    """Profile management options."""
    keyboard = [
        [
            InlineKeyboardButton("✏️ Edit Name", callback_data="profile_edit_name"),
            InlineKeyboardButton("📧 Edit Email", callback_data="profile_edit_email")
        ],
        [
            InlineKeyboardButton("🔗 Edit Links", callback_data="profile_edit_links"),
            InlineKeyboardButton("🎯 Edit Targets", callback_data="profile_edit_targets")
        ],
        [
            InlineKeyboardButton("📊 My Stats", callback_data="profile_stats"),
            InlineKeyboardButton("🔙 Back", callback_data="menu_main")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_admin_keyboard() -> InlineKeyboardMarkup:
    """Admin panel options."""
    keyboard = [
        [
            InlineKeyboardButton("👥 View Users", callback_data="admin_list_users"),
            InlineKeyboardButton("⏳ Pending Approval", callback_data="admin_pending")
        ],
        [
            InlineKeyboardButton("📊 System Stats", callback_data="admin_stats"),
            InlineKeyboardButton("🔙 Back", callback_data="menu_main")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_find_options_keyboard() -> InlineKeyboardMarkup:
    """Options for company discovery."""
    keyboard = [
        [
            InlineKeyboardButton("🔎 Auto Search (10)", callback_data="find_auto_10"),
            InlineKeyboardButton("🔎 Auto Search (20)", callback_data="find_auto_20")
        ],
        [
            InlineKeyboardButton("📁 Load Directories", callback_data="find_directories"),
            InlineKeyboardButton("📋 View Database", callback_data="find_status")
        ],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="menu_main")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_send_options_keyboard() -> InlineKeyboardMarkup:
    """Options for email sending."""
    keyboard = [
        [
            InlineKeyboardButton("📧 Send (Dry Run)", callback_data="send_dry"),
            InlineKeyboardButton("📧 Send (Live)", callback_data="send_live")
        ],
        [
            InlineKeyboardButton("📊 View Pending", callback_data="send_pending"),
            InlineKeyboardButton("🔙 Back", callback_data="menu_main")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_followup_keyboard(action: str) -> InlineKeyboardMarkup:
    """Context-aware follow-up options."""
    if action == "find":
        keyboard = [
            [InlineKeyboardButton("📧 Extract Contacts", callback_data="action_extract")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="menu_main")]
        ]
    elif action == "extract":
        keyboard = [
            [InlineKeyboardButton("📤 Send Emails", callback_data="action_send")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="menu_main")]
        ]
    elif action == "send":
        keyboard = [
            [InlineKeyboardButton("📊 View Status", callback_data="action_status")],
            [InlineKeyboardButton("🔙 Back to Menu", callback_data="menu_main")]
        ]
    else:
        keyboard = [[InlineKeyboardButton("🔙 Back to Menu", callback_data="menu_main")]]
    
    return InlineKeyboardMarkup(keyboard)


# =============================================================================
# COMMAND HANDLERS
# =============================================================================

@authorized_only
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    user = update.effective_user
    ctx = get_user_context(user.id)
    ctx.reset()
    
    # Get user profile info
    profile = profile_manager.get_user(str(user.id))
    profile_info = ""
    if profile:
        profile_info = f"\n📧 Logged in as: *{profile.name}*"
    elif is_admin(user.id):
        profile_info = "\n🔐 *Admin Mode*"
    
    welcome_text = f"""
🤖 *Internship Outreach Automation*

Welcome, {user.first_name}!{profile_info}

This bot helps you discover companies and send compliant internship outreach emails.

*Available Actions:*
• 🔍 Find Companies - Discover tech companies
• 📧 Extract Contacts - Find HR/hiring emails
• 📤 Send Emails - Send outreach emails
• 👤 Profile - Manage your profile
• 📊 Status - View system status

Use the menu below or type /help for commands.
"""
    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=get_main_menu_keyboard(user.id)
    )


async def cmd_register(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /register command - register new users."""
    user = update.effective_user
    user_id = str(user.id)
    
    # Check if already registered
    if profile_manager.user_exists(user_id):
        profile = profile_manager.get_user(user_id)
        if profile.is_approved:
            await update.message.reply_text(
                "✅ You're already registered and approved!\n\nUse /start to access the menu."
            )
        else:
            await update.message.reply_text(
                "⏳ You're registered but pending approval.\n\n"
                "Please wait for admin approval."
            )
        return
    
    # Admin is auto-approved
    if is_admin(user.id):
        await update.message.reply_text(
            "🔐 You're the admin! No registration needed.\n\nUse /start to begin."
        )
        return
    
    # Start registration conversation
    ctx = get_user_context(user.id)
    ctx.state = BotState.AWAITING_INPUT
    ctx.pending_input_type = "register_name"
    
    # Store basic info from Telegram
    context.user_data['reg_telegram_name'] = user.first_name
    context.user_data['reg_telegram_username'] = user.username
    
    await update.message.reply_text(
        "📝 *Registration*\n\n"
        "Let's set up your profile for sending internship outreach emails.\n\n"
        "*Step 1/4:* What's your full name?\n\n"
        f"(Suggestion: {user.first_name})",
        parse_mode='Markdown'
    )


async def handle_registration_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle registration conversation flow."""
    user = update.effective_user
    user_id = str(user.id)
    ctx = get_user_context(user.id)
    text = update.message.text.strip()
    
    if ctx.pending_input_type == "register_name":
        context.user_data['reg_name'] = text
        ctx.pending_input_type = "register_email"
        await update.message.reply_text(
            f"✅ Great, *{text}*!\n\n"
            "*Step 2/4:* What's your email address?\n"
            "(This will be used for sending outreach emails)",
            parse_mode='Markdown'
        )
    
    elif ctx.pending_input_type == "register_email":
        # Basic email validation
        if "@" not in text or "." not in text:
            await update.message.reply_text("❌ Please enter a valid email address.")
            return
        
        context.user_data['reg_email'] = text
        ctx.pending_input_type = "register_password"
        await update.message.reply_text(
            "✅ Email saved!\n\n"
            "*Step 3/4:* Enter your Gmail App Password\n"
            "(Generate at: https://myaccount.google.com/apppasswords)\n\n"
            "⚠️ This is stored securely for sending emails.",
            parse_mode='Markdown'
        )
    
    elif ctx.pending_input_type == "register_password":
        context.user_data['reg_password'] = text
        ctx.pending_input_type = "register_industries"
        
        # Delete password message for security
        try:
            await update.message.delete()
        except:
            pass
        
        await update.message.reply_text(
            "✅ Password saved securely!\n\n"
            "*Step 4/4:* What industries are you targeting?\n"
            "(Comma-separated, e.g.: Tech, Finance, AI, HealthCare)",
            parse_mode='Markdown'
        )
    
    elif ctx.pending_input_type == "register_industries":
        context.user_data['reg_industries'] = text
        
        # Create user profile
        result = profile_manager.create_user(
            telegram_id=user_id,
            name=context.user_data.get('reg_name', user.first_name),
            email=context.user_data.get('reg_email', ''),
            smtp_username=context.user_data.get('reg_email', ''),
            smtp_password=context.user_data.get('reg_password', ''),
            target_industries=text,
            target_locations="Lagos,Abuja",
            linkedin_url=f"https://t.me/{user.username}" if user.username else ""
        )
        
        # Clear registration data
        for key in list(context.user_data.keys()):
            if key.startswith('reg_'):
                del context.user_data[key]
        
        ctx.reset()
        
        if result['status'] == 'created':
            await update.message.reply_text(
                "🎉 *Registration Complete!*\n\n"
                "Your profile has been created and is pending admin approval.\n\n"
                "You'll be notified once approved. In the meantime, you can:\n"
                "• Use /profile to view your profile\n"
                "• Wait for admin approval to access full features",
                parse_mode='Markdown'
            )
            
            # Notify admin
            if ADMIN_USER_ID:
                try:
                    admin_msg = (
                        f"🆕 *New Registration*\n\n"
                        f"User: {context.user_data.get('reg_name', user.first_name)}\n"
                        f"Telegram ID: {user_id}\n"
                        f"Industries: {text}\n\n"
                        f"Use /admin to approve."
                    )
                    await context.bot.send_message(
                        chat_id=int(ADMIN_USER_ID),
                        text=admin_msg,
                        parse_mode='Markdown'
                    )
                except:
                    pass
        else:
            await update.message.reply_text(
                f"❌ Registration failed: {result.get('message', 'Unknown error')}\n\n"
                "Please try again with /register"
            )


@authorized_only
async def cmd_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /profile command - show user profile."""
    user = update.effective_user
    user_id = str(user.id)
    
    # Admin viewing their own profile
    if is_admin(user.id):
        profile = profile_manager.get_user(user_id)
        if not profile:
            await update.message.reply_text(
                "🔐 *Admin Profile*\n\n"
                "You're using admin mode with system defaults.\n\n"
                "Use /register if you want a personal profile.",
                parse_mode='Markdown',
                reply_markup=get_main_menu_keyboard(user.id)
            )
            return
    else:
        profile = profile_manager.get_user(user_id)
    
    if not profile:
        await update.message.reply_text(
            "❌ Profile not found. Use /register to create one."
        )
        return
    
    status_emoji = "✅" if profile.is_approved else "⏳"
    
    profile_text = f"""
👤 *Your Profile*

*Name:* {profile.name}
*Email:* {profile.email}
*Status:* {status_emoji} {'Approved' if profile.is_approved else 'Pending Approval'}

*Target Industries:* {profile.target_industries}
*Target Locations:* {profile.target_locations}
*Target Role:* {profile.target_role}

*Links:*
• LinkedIn: {profile.linkedin_url or 'Not set'}
• Portfolio: {profile.portfolio_url or 'Not set'}
• GitHub: {profile.github_url or 'Not set'}

*Stats:*
• Total Emails Sent: {profile.total_emails_sent}
• Daily Limit: {profile.daily_email_limit}
"""
    await update.message.reply_text(
        profile_text,
        parse_mode='Markdown',
        reply_markup=get_profile_keyboard()
    )


@admin_only
async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /admin command - admin panel."""
    users = profile_manager.list_users()
    pending = [u for u in users if not u.is_approved]
    approved = [u for u in users if u.is_approved]
    
    admin_text = f"""
🔐 *Admin Panel*

*Users Overview:*
• Total Registered: {len(users)}
• Approved: {len(approved)}
• Pending Approval: {len(pending)}

Select an action below:
"""
    await update.message.reply_text(
        admin_text,
        parse_mode='Markdown',
        reply_markup=get_admin_keyboard()
    )


@admin_only
async def cmd_approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /approve command - approve a user."""
    args = context.args
    
    if not args:
        await update.message.reply_text(
            "Usage: /approve <telegram_id>\n\n"
            "Use /admin to see pending users."
        )
        return
    
    target_id = args[0]
    user = profile_manager.get_user(target_id)
    
    if not user:
        await update.message.reply_text(f"❌ User {target_id} not found.")
        return
    
    if user.is_approved:
        await update.message.reply_text(f"ℹ️ User {user.name} is already approved.")
        return
    
    result = profile_manager.approve_user(target_id)
    
    if result['status'] == 'updated':
        await update.message.reply_text(f"✅ User *{user.name}* has been approved!", parse_mode='Markdown')
        
        # Notify the user
        try:
            await context.bot.send_message(
                chat_id=int(target_id),
                text="🎉 *Congratulations!*\n\nYour registration has been approved!\n\nUse /start to begin.",
                parse_mode='Markdown'
            )
        except:
            pass
    else:
        await update.message.reply_text(f"❌ Failed to approve: {result.get('message')}")


@authorized_only
async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    user_id = update.effective_user.id
    
    help_text = """
📚 *Bot Commands*

*Main Commands:*
/start - Show main menu
/help - Show this help
/status - System status

*Outreach:*
/find - Find companies
/extract - Extract contacts
/send - Send emails
/stop - Stop running task

*Profile:*
/register - Create your profile
/profile - View/edit profile

*Workflow:*
1. Register your profile
2. Find companies
3. Extract contacts
4. Send emails

*Rate Limits:*
• 10 emails/day per user
• 5 emails/hour

*Compliance:*
All emails include opt-out option and follow CAN-SPAM guidelines.
"""
    
    # Add admin commands for admin user
    if is_admin(user_id):
        help_text += """
*Admin Commands:*
/admin - Admin panel
/approve <id> - Approve user
"""
    
    await update.message.reply_text(help_text, parse_mode='Markdown')


@authorized_only
async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command - show system status."""
    await update.message.reply_text("⏳ Fetching status...")
    
    try:
        # Run status command
        result = subprocess.run(
            [sys.executable, "main.py", "status"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=EXECUTION_DIR,
            timeout=30
        )
        
        output = result.stdout or result.stderr or "No output"
        
        # Truncate if too long
        if len(output) > 4000:
            output = output[:4000] + "\n... (truncated)"
        
        await update.message.reply_text(
            f"```\n{output}\n```",
            parse_mode='Markdown',
            reply_markup=get_main_menu_keyboard()
        )
    except subprocess.TimeoutExpired:
        await update.message.reply_text("❌ Status check timed out")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")


@authorized_only
async def cmd_find(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /find command - show company search options."""
    await update.message.reply_text(
        "🔍 *Find Companies*\n\nSelect a search option:",
        parse_mode='Markdown',
        reply_markup=get_find_options_keyboard()
    )


@authorized_only
async def cmd_extract(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /extract command - extract contacts from leads."""
    await update.message.reply_text("⏳ Starting contact extraction...")
    
    ctx = get_user_context(update.effective_user.id)
    ctx.set_state(BotState.EXTRACTING, "extract")
    
    try:
        result = subprocess.run(
            [sys.executable, "extract_contacts.py", "--auto"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=EXECUTION_DIR,
            timeout=120
        )
        
        output = result.stdout or result.stderr or "Extraction complete"
        
        if len(output) > 4000:
            output = output[:4000] + "\n... (truncated)"
        
        ctx.set_state(BotState.IDLE)
        ctx.set_result({"action": "extract", "success": result.returncode == 0})
        
        await update.message.reply_text(
            f"📧 *Contact Extraction*\n\n```\n{output}\n```",
            parse_mode='Markdown',
            reply_markup=get_followup_keyboard("extract")
        )
    except subprocess.TimeoutExpired:
        ctx.set_state(BotState.IDLE)
        await update.message.reply_text("❌ Extraction timed out")
    except Exception as e:
        ctx.set_state(BotState.IDLE)
        await update.message.reply_text(f"❌ Error: {e}")


@authorized_only
async def cmd_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /send command - show send options."""
    await update.message.reply_text(
        "📤 *Send Outreach Emails*\n\nSelect send mode:",
        parse_mode='Markdown',
        reply_markup=get_send_options_keyboard()
    )


@authorized_only
async def cmd_stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stop command - emergency halt."""
    ctx = get_user_context(update.effective_user.id)
    
    if process_manager.stop_process():
        ctx.reset()
        await update.message.reply_text(
            "🛑 *Process Stopped*\n\nRunning task has been terminated.",
            parse_mode='Markdown',
            reply_markup=get_main_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            "ℹ️ No task is currently running.",
            reply_markup=get_main_menu_keyboard()
        )


# =============================================================================
# CALLBACK QUERY HANDLERS
# =============================================================================

@authorized_callback
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline keyboard button presses."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user_id = update.effective_user.id
    ctx = get_user_context(user_id)
    
    # Menu navigation
    if data == "menu_main":
        ctx.reset()
        await query.edit_message_text(
            "🤖 *Main Menu*\n\nSelect an action:",
            parse_mode='Markdown',
            reply_markup=get_main_menu_keyboard(user_id)
        )
        return
    
    # Action handlers
    if data == "action_find":
        await query.edit_message_text(
            "🔍 *Find Companies*\n\nSelect a search option:",
            parse_mode='Markdown',
            reply_markup=get_find_options_keyboard()
        )
    
    elif data == "action_extract":
        await query.edit_message_text("⏳ Starting contact extraction...")
        await run_extraction(query)
    
    elif data == "action_send":
        await query.edit_message_text(
            "📤 *Send Outreach Emails*\n\nSelect send mode:",
            parse_mode='Markdown',
            reply_markup=get_send_options_keyboard()
        )
    
    elif data == "action_status":
        await query.edit_message_text("⏳ Fetching status...")
        await run_status(query)
    
    elif data == "action_profile":
        await handle_profile_view(query, user_id)
    
    elif data == "action_settings":
        await handle_settings_view(query, user_id)
    
    elif data == "action_admin":
        if is_admin(user_id):
            await handle_admin_view(query)
        else:
            await query.edit_message_text("⛔ Admin access required.")
    
    elif data == "action_stop":
        if process_manager.stop_process():
            ctx.reset()
            await query.edit_message_text(
                "🛑 *Process Stopped*\n\nRunning task terminated.",
                parse_mode='Markdown',
                reply_markup=get_main_menu_keyboard(user_id)
            )
        else:
            await query.edit_message_text(
                "ℹ️ No task currently running.",
                reply_markup=get_main_menu_keyboard(user_id)
            )
    
    elif data == "action_help":
        help_text = """
📚 *Quick Help*

• 🔍 Find - Discover companies
• 📧 Extract - Get HR contacts
• 📤 Send - Email outreach
• 👤 Profile - Your settings
• 📊 Status - System info
• ⏹️ Stop - Halt tasks

Type /help for full documentation.
"""
        await query.edit_message_text(
            help_text,
            parse_mode='Markdown',
            reply_markup=get_main_menu_keyboard(user_id)
        )
    
    # Profile options
    elif data.startswith("profile_"):
        await handle_profile_action(query, data, user_id, context)
    
    # Admin options
    elif data.startswith("admin_"):
        if is_admin(user_id):
            await handle_admin_action(query, data, context)
        else:
            await query.edit_message_text("⛔ Admin access required.")
    
    # Find options
    elif data.startswith("find_"):
        await handle_find_action(query, data, ctx)
    
    # Send options
    elif data.startswith("send_"):
        await handle_send_action(query, data, ctx)


async def handle_profile_view(query, user_id: int):
    """Show user profile."""
    profile = profile_manager.get_user(str(user_id))
    
    if not profile and is_admin(user_id):
        await query.edit_message_text(
            "🔐 *Admin Mode*\n\n"
            "You're using admin defaults.\n"
            "Use /register for a personal profile.",
            parse_mode='Markdown',
            reply_markup=get_main_menu_keyboard(user_id)
        )
        return
    
    if not profile:
        await query.edit_message_text(
            "❌ Profile not found.\nUse /register to create one.",
            reply_markup=get_main_menu_keyboard(user_id)
        )
        return
    
    status_emoji = "✅" if profile.is_approved else "⏳"
    
    profile_text = f"""
👤 *Your Profile*

*Name:* {profile.name}
*Email:* {profile.email}
*Status:* {status_emoji} {'Approved' if profile.is_approved else 'Pending'}

*Targets:*
• Industries: {profile.target_industries}
• Locations: {profile.target_locations}

*Stats:*
• Emails Sent: {profile.total_emails_sent}
• Daily Limit: {profile.daily_email_limit}
"""
    await query.edit_message_text(
        profile_text,
        parse_mode='Markdown',
        reply_markup=get_profile_keyboard()
    )


async def handle_settings_view(query, user_id: int):
    """Show settings options."""
    profile = profile_manager.get_user(str(user_id))
    
    if not profile:
        await query.edit_message_text(
            "❌ No profile found. Use /register first.",
            reply_markup=get_main_menu_keyboard(user_id)
        )
        return
    
    settings_text = f"""
⚙️ *Settings*

*Current Configuration:*
• SMTP Host: {profile.smtp_host}
• SMTP Port: {profile.smtp_port}
• Daily Limit: {profile.daily_email_limit}
• Hourly Limit: {profile.hourly_email_limit}

*Target Settings:*
• Industries: {profile.target_industries}
• Locations: {profile.target_locations}
• Role: {profile.target_role}

Use buttons below to edit settings.
"""
    keyboard = [
        [
            InlineKeyboardButton("🎯 Edit Targets", callback_data="profile_edit_targets"),
            InlineKeyboardButton("📧 SMTP Settings", callback_data="profile_edit_smtp")
        ],
        [InlineKeyboardButton("🔙 Back", callback_data="menu_main")]
    ]
    
    await query.edit_message_text(
        settings_text,
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_admin_view(query):
    """Show admin panel."""
    users = profile_manager.list_users()
    pending = [u for u in users if not u.is_approved]
    approved = [u for u in users if u.is_approved]
    
    admin_text = f"""
🔐 *Admin Panel*

*Users Overview:*
• Total Registered: {len(users)}
• Approved: {len(approved)}
• Pending: {len(pending)}

Select an action:
"""
    await query.edit_message_text(
        admin_text,
        parse_mode='Markdown',
        reply_markup=get_admin_keyboard()
    )


async def handle_profile_action(query, data: str, user_id: int, context):
    """Handle profile-related callback actions."""
    if data == "profile_stats":
        stats = profile_manager.get_user_stats(str(user_id))
        if not stats:
            await query.edit_message_text(
                "❌ Could not load stats.",
                reply_markup=get_profile_keyboard()
            )
            return
        
        stats_text = f"""
📊 *Your Statistics*

*Email Activity:*
• Sent Today: {stats['emails_sent_today']}/{stats['daily_limit']}
• Remaining: {stats['remaining_today']}
• Total Sent: {stats['total_emails_sent']}

*Leads:*
• Total Leads: {stats['total_leads']}
• By Status: {stats['leads_by_status']}

*Targeting:*
• Industries: {', '.join(stats['target_industries'])}
• Locations: {', '.join(stats['target_locations'])}
"""
        await query.edit_message_text(
            stats_text,
            parse_mode='Markdown',
            reply_markup=get_profile_keyboard()
        )
    
    elif data == "profile_edit_targets":
        ctx = get_user_context(user_id)
        ctx.state = BotState.AWAITING_INPUT
        ctx.pending_input_type = "edit_industries"
        
        await query.edit_message_text(
            "🎯 *Edit Target Industries*\n\n"
            "Enter your target industries (comma-separated):\n\n"
            "Example: Tech, Finance, AI, HealthCare",
            parse_mode='Markdown'
        )
    
    elif data in ["profile_edit_name", "profile_edit_email", "profile_edit_links", "profile_edit_smtp"]:
        ctx = get_user_context(user_id)
        ctx.state = BotState.AWAITING_INPUT
        
        if data == "profile_edit_name":
            ctx.pending_input_type = "edit_name"
            await query.edit_message_text("✏️ Enter your new name:")
        elif data == "profile_edit_email":
            ctx.pending_input_type = "edit_email"
            await query.edit_message_text("📧 Enter your new email address:")
        elif data == "profile_edit_links":
            ctx.pending_input_type = "edit_linkedin"
            await query.edit_message_text("🔗 Enter your LinkedIn URL (or 'skip'):")
        elif data == "profile_edit_smtp":
            ctx.pending_input_type = "edit_smtp_password"
            await query.edit_message_text(
                "🔐 Enter your new Gmail App Password:\n\n"
                "⚠️ This message will be deleted for security."
            )


async def handle_admin_action(query, data: str, context):
    """Handle admin-related callback actions."""
    if data == "admin_list_users":
        users = profile_manager.list_users()
        
        if not users:
            await query.edit_message_text(
                "👥 *Registered Users*\n\nNo users registered yet.",
                parse_mode='Markdown',
                reply_markup=get_admin_keyboard()
            )
            return
        
        user_list = []
        for u in users[:15]:  # Limit to 15
            status = "✅" if u.is_approved else "⏳"
            user_list.append(f"{status} {u.name} ({u.telegram_id})")
        
        text = "👥 *Registered Users*\n\n" + "\n".join(user_list)
        if len(users) > 15:
            text += f"\n\n... and {len(users) - 15} more"
        
        await query.edit_message_text(
            text,
            parse_mode='Markdown',
            reply_markup=get_admin_keyboard()
        )
    
    elif data == "admin_pending":
        users = profile_manager.list_users()
        pending = [u for u in users if not u.is_approved]
        
        if not pending:
            await query.edit_message_text(
                "⏳ *Pending Approvals*\n\nNo pending users!",
                parse_mode='Markdown',
                reply_markup=get_admin_keyboard()
            )
            return
        
        keyboard = []
        for u in pending[:5]:  # Max 5 buttons
            keyboard.append([
                InlineKeyboardButton(
                    f"✅ Approve {u.name}",
                    callback_data=f"admin_approve_{u.telegram_id}"
                )
            ])
        keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="action_admin")])
        
        await query.edit_message_text(
            f"⏳ *Pending Approvals ({len(pending)})*\n\n"
            "Click to approve:",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data.startswith("admin_approve_"):
        target_id = data.replace("admin_approve_", "")
        user = profile_manager.get_user(target_id)
        
        if not user:
            await query.edit_message_text("❌ User not found.")
            return
        
        result = profile_manager.approve_user(target_id)
        
        if result['status'] == 'updated':
            await query.edit_message_text(
                f"✅ *{user.name}* has been approved!",
                parse_mode='Markdown',
                reply_markup=get_admin_keyboard()
            )
            
            # Notify the user
            try:
                await context.bot.send_message(
                    chat_id=int(target_id),
                    text="🎉 *Your registration has been approved!*\n\nUse /start to begin.",
                    parse_mode='Markdown'
                )
            except:
                pass
        else:
            await query.edit_message_text(
                f"❌ Failed: {result.get('message')}",
                reply_markup=get_admin_keyboard()
            )
    
    elif data == "admin_stats":
        users = profile_manager.list_users()
        total_emails = sum(u.total_emails_sent for u in users)
        approved = len([u for u in users if u.is_approved])
        
        stats_text = f"""
📊 *System Statistics*

*Users:*
• Total Registered: {len(users)}
• Approved: {approved}
• Pending: {len(users) - approved}

*Emails:*
• Total Sent (all users): {total_emails}

*System:*
• Database: users.db
• Status: Active
"""
        await query.edit_message_text(
            stats_text,
            parse_mode='Markdown',
            reply_markup=get_admin_keyboard()
        )


async def handle_find_action(query, data: str, ctx: BotContext):
    """Handle company finding actions."""
    ctx.set_state(BotState.SEARCHING, "find")
    
    if data == "find_auto_10":
        await query.edit_message_text("🔍 Starting auto-discovery (10 companies)...")
        await run_research(query, "--count", "10")
    
    elif data == "find_auto_20":
        await query.edit_message_text("🔍 Starting auto-discovery (20 companies)...")
        await run_research(query, "--count", "20")
    
    elif data == "find_directories":
        await query.edit_message_text("📁 Loading from directories...")
        await run_research(query, "directories")
    
    elif data == "find_status":
        await query.edit_message_text("⏳ Fetching lead database...")
        await run_research(query, "status")


async def handle_send_action(query, data: str, ctx: BotContext):
    """Handle email sending actions."""
    ctx.set_state(BotState.SENDING, "send")
    
    if data == "send_dry":
        await query.edit_message_text("📧 Running dry run...")
        await run_send(query, dry_run=True)
    
    elif data == "send_live":
        await query.edit_message_text("📧 Starting live send...")
        await run_send(query, dry_run=False)
    
    elif data == "send_pending":
        await query.edit_message_text("⏳ Fetching pending contacts...")
        await run_pending_view(query)


# =============================================================================
# TASK RUNNERS
# =============================================================================

async def run_research(query, *args):
    """Run research agent."""
    try:
        cmd = [sys.executable, "research_agent.py", "auto"] + list(args)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=EXECUTION_DIR,
            timeout=180
        )
        
        output = result.stdout or result.stderr or "No output"
        
        if len(output) > 4000:
            output = output[:4000] + "\n... (truncated)"
        
        await query.edit_message_text(
            f"🔍 *Research Results*\n\n```\n{output}\n```",
            parse_mode='Markdown',
            reply_markup=get_followup_keyboard("find")
        )
    except subprocess.TimeoutExpired:
        await query.edit_message_text(
            "❌ Search timed out",
            reply_markup=get_main_menu_keyboard()
        )
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error: {e}",
            reply_markup=get_main_menu_keyboard()
        )


async def run_extraction(query):
    """Run contact extraction."""
    try:
        result = subprocess.run(
            [sys.executable, "-c", """
import sys
sys.path.insert(0, '.')
from extract_contacts import get_contacts_summary, load_contacts
summary = get_contacts_summary()
contacts = load_contacts()
print(f"Total Contacts: {summary['total_contacts']}")
print(f"By Confidence: {summary.get('by_confidence', {})}")
print(f"By Status: {summary.get('by_status', {})}")
print(f"\\nRecent Contacts:")
for c in contacts[-5:]:
    print(f"  - {c['contact_email']} ({c['company_name']})")
"""],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=EXECUTION_DIR,
            timeout=60
        )
        
        output = result.stdout or result.stderr or "No contacts found"
        
        await query.edit_message_text(
            f"📧 *Contact Database*\n\n```\n{output}\n```",
            parse_mode='Markdown',
            reply_markup=get_followup_keyboard("extract")
        )
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error: {e}",
            reply_markup=get_main_menu_keyboard()
        )


async def run_status(query):
    """Run status check."""
    try:
        result = subprocess.run(
            [sys.executable, "main.py", "status"],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=EXECUTION_DIR,
            timeout=30
        )
        
        output = result.stdout or result.stderr or "No status available"
        
        if len(output) > 4000:
            output = output[:4000] + "\n... (truncated)"
        
        await query.edit_message_text(
            f"```\n{output}\n```",
            parse_mode='Markdown',
            reply_markup=get_main_menu_keyboard()
        )
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error: {e}",
            reply_markup=get_main_menu_keyboard()
        )


async def run_send(query, dry_run: bool = True):
    """Run email sending."""
    try:
        cmd = [sys.executable, "main.py", "send"]
        if dry_run:
            cmd.append("--dry-run")
        
        # Use Popen for potential long-running task
        process_manager.start_process(cmd)
        
        returncode, output = process_manager.wait_and_get_output(timeout=300)
        
        if len(output) > 4000:
            output = output[:4000] + "\n... (truncated)"
        
        status = "Dry Run Complete" if dry_run else "Send Complete"
        
        await query.edit_message_text(
            f"📤 *{status}*\n\n```\n{output}\n```",
            parse_mode='Markdown',
            reply_markup=get_followup_keyboard("send")
        )
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error: {e}",
            reply_markup=get_main_menu_keyboard()
        )


async def run_pending_view(query):
    """View pending contacts."""
    try:
        result = subprocess.run(
            [sys.executable, "-c", """
import sys
sys.path.insert(0, '.')
from extract_contacts import get_pending_contacts
pending = get_pending_contacts()
print(f"Pending Contacts: {len(pending)}")
print("\\nReady to Email:")
for c in pending[:10]:
    print(f"  - {c['contact_email']} @ {c['company_name']}")
if len(pending) > 10:
    print(f"  ... and {len(pending) - 10} more")
"""],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            cwd=EXECUTION_DIR,
            timeout=30
        )
        
        output = result.stdout or result.stderr or "No pending contacts"
        
        await query.edit_message_text(
            f"📋 *Pending Contacts*\n\n```\n{output}\n```",
            parse_mode='Markdown',
            reply_markup=get_send_options_keyboard()
        )
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error: {e}",
            reply_markup=get_main_menu_keyboard()
        )


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================
# TEXT INPUT HANDLER (for registration and profile editing)
# =============================================================================

async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle free text input for registration and profile editing."""
    user = update.effective_user
    user_id = str(user.id)
    ctx = get_user_context(user.id)
    
    # Not awaiting input
    if ctx.state != BotState.AWAITING_INPUT:
        return
    
    text = update.message.text.strip()
    
    # Registration flow
    if ctx.pending_input_type and ctx.pending_input_type.startswith("register_"):
        await handle_registration_input(update, context)
        return
    
    # Profile editing
    if ctx.pending_input_type == "edit_name":
        result = profile_manager.update_user(user_id, name=text)
        ctx.reset()
        await update.message.reply_text(
            f"✅ Name updated to: *{text}*",
            parse_mode='Markdown',
            reply_markup=get_profile_keyboard()
        )
    
    elif ctx.pending_input_type == "edit_email":
        if "@" not in text or "." not in text:
            await update.message.reply_text("❌ Invalid email. Try again:")
            return
        result = profile_manager.update_user(user_id, email=text, smtp_username=text)
        ctx.reset()
        await update.message.reply_text(
            f"✅ Email updated to: *{text}*",
            parse_mode='Markdown',
            reply_markup=get_profile_keyboard()
        )
    
    elif ctx.pending_input_type == "edit_industries":
        result = profile_manager.update_user(user_id, target_industries=text)
        ctx.reset()
        await update.message.reply_text(
            f"✅ Target industries updated to: *{text}*",
            parse_mode='Markdown',
            reply_markup=get_profile_keyboard()
        )
    
    elif ctx.pending_input_type == "edit_linkedin":
        if text.lower() != 'skip':
            result = profile_manager.update_user(user_id, linkedin_url=text)
        ctx.pending_input_type = "edit_portfolio"
        await update.message.reply_text("🔗 Enter your Portfolio URL (or 'skip'):")
    
    elif ctx.pending_input_type == "edit_portfolio":
        if text.lower() != 'skip':
            result = profile_manager.update_user(user_id, portfolio_url=text)
        ctx.pending_input_type = "edit_github"
        await update.message.reply_text("🔗 Enter your GitHub URL (or 'skip'):")
    
    elif ctx.pending_input_type == "edit_github":
        if text.lower() != 'skip':
            result = profile_manager.update_user(user_id, github_url=text)
        ctx.reset()
        await update.message.reply_text(
            "✅ Links updated!",
            reply_markup=get_profile_keyboard()
        )
    
    elif ctx.pending_input_type == "edit_smtp_password":
        # Delete password message for security
        try:
            await update.message.delete()
        except:
            pass
        
        result = profile_manager.update_user(user_id, smtp_password=text)
        ctx.reset()
        await update.message.reply_text(
            "✅ SMTP password updated securely!",
            reply_markup=get_profile_keyboard()
        )


# =============================================================================
# CONFIGURATION
# =============================================================================

def validate_config() -> bool:
    """Validate bot configuration."""
    errors = []
    
    if not TELEGRAM_BOT_TOKEN:
        errors.append("TELEGRAM_BOT_TOKEN not set in .env")
    
    if not ADMIN_USER_ID:
        errors.append("ALLOWED_USER_ID not set in .env (admin user ID)")
    
    if errors:
        print("❌ Configuration errors:")
        for e in errors:
            print(f"   - {e}")
        print("\nPlease update your .env file.")
        return False
    
    return True


def test_config():
    """Test configuration and print status."""
    print("\n" + "="*50)
    print("  TELEGRAM BOT CONFIGURATION TEST")
    print("="*50)
    
    print(f"\n[Execution Directory] {EXECUTION_DIR}")
    print(f"[Base Directory] {BASE_DIR}")
    
    print(f"\n[Bot Token] {'Set' if TELEGRAM_BOT_TOKEN else 'Missing'}")
    print(f"[Admin User] {ADMIN_USER_ID or 'Not set'}")
    
    # Check user database
    users = profile_manager.list_users()
    print(f"\n[Registered Users] {len(users)}")
    approved = len([u for u in users if u.is_approved])
    print(f"   Approved: {approved}")
    print(f"   Pending: {len(users) - approved}")
    
    # Check execution scripts
    scripts = [
        "main.py", "research_agent.py", "extract_contacts.py",
        "send_email.py", "scrape_companies.py", "user_profiles.py"
    ]
    
    print("\n[Execution Scripts]")
    for script in scripts:
        path = EXECUTION_DIR / script
        status = "[OK]" if path.exists() else "[MISSING]"
        print(f"   {status} {script}")
    
    # Check data files
    print("\n[Data Files]")
    tmp_dir = BASE_DIR / ".tmp"
    data_files = ["leads.json", "contacts.json", "sent_log.json", "users.db"]
    for f in data_files:
        path = tmp_dir / f
        status = "[OK]" if path.exists() else "[WARNING]"
        print(f"   {status} {f}")
    
    print("\n" + "="*50)
    
    return validate_config()


def main():
    """Main entry point."""
    # Check for test mode
    if "--test" in sys.argv:
        success = test_config()
        sys.exit(0 if success else 1)
    
    # Validate configuration
    if not validate_config():
        sys.exit(1)
    
    print("\n[Starting Telegram Bot - Multi-User Mode]")
    print(f"[Execution directory] {EXECUTION_DIR}")
    print(f"[Admin user ID] {ADMIN_USER_ID}")
    
    users = profile_manager.list_users()
    print(f"[Registered users] {len(users)}")
    print("\nPress Ctrl+C to stop.\n")
    
    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Add command handlers
    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("help", cmd_help))
    application.add_handler(CommandHandler("status", cmd_status))
    application.add_handler(CommandHandler("find", cmd_find))
    application.add_handler(CommandHandler("extract", cmd_extract))
    application.add_handler(CommandHandler("send", cmd_send))
    application.add_handler(CommandHandler("stop", cmd_stop))
    
    # Multi-user commands
    application.add_handler(CommandHandler("register", cmd_register))
    application.add_handler(CommandHandler("profile", cmd_profile))
    application.add_handler(CommandHandler("admin", cmd_admin))
    application.add_handler(CommandHandler("approve", cmd_approve))
    
    # Add callback handler for inline keyboards
    application.add_handler(CallbackQueryHandler(handle_callback))
    
    # Add text handler for registration/editing (must be after command handlers)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_input))
    
    # Run the bot
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
