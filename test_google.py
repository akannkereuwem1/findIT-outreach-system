try:
    from googlesearch import search
    print("Import successful. Testing Google search...")
    
    # googlesearch-python supports advanced=True to get title/description
    results = search("python programming", num_results=5, advanced=True)
    
    count = 0
    for r in results:
        try:
            print(f"- {r.title}: {r.url}")
            count += 1
            if count >= 5: break
        except Exception as e:
            print(f"Error processing result: {e}")
            
    if count == 0:
        print("No results found.")
    else:
        print(f"Total results: {count}")

except Exception as e:
    print(f"Error: {e}")
