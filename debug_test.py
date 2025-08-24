# ABOUTME: Debug script to test git-grepper functionality and troubleshoot issues
# ABOUTME: Helps understand why matches are found but no details are displayed

from main import GitGrepper

def debug_search(search_string, branch_pattern):
    grepper = GitGrepper()
    
    print(f"=== Debugging search for '{search_string}' in pattern '{branch_pattern}' ===")
    
    # Get matching branches
    matching_branches = grepper.get_matching_branches(branch_pattern)
    print(f"Found {len(matching_branches)} matching branches: {matching_branches}")
    
    for branch in matching_branches[:3]:  # Test first 3 branches
        print(f"\n--- Testing branch: {branch} ---")
        
        # Get diff and commits
        diff = grepper.get_diff_against_merge_base(branch)
        commits = grepper.get_commit_messages(branch)
        
        print(f"Diff length: {len(diff)} characters")
        print(f"Commits: {repr(commits[:100])}...")  # First 100 chars
        
        # Test pattern matching
        diff_match = grepper.search_pattern_in_diff(search_string, diff)
        commit_match = grepper.search_pattern_in_commits(search_string, commits)
        
        print(f"Diff contains '{search_string}': {diff_match}")
        print(f"Commits contain '{search_string}': {commit_match}")
        
        # Test line extraction
        if diff_match:
            diff_matches = grepper.extract_matching_lines(diff, search_string, branch)
            print(f"Extracted {len(diff_matches)} diff line matches")
            for match in diff_matches[:2]:  # Show first 2
                print(f"  - {match.line_type}: {match.filename}: {match.line_content[:50]}...")
        
        if commit_match:
            commit_matches = grepper.extract_matching_commits(commits, search_string, branch)
            print(f"Extracted {len(commit_matches)} commit matches")
            for match in commit_matches[:2]:  # Show first 2
                print(f"  - commit: {match.line_content[:50]}...")
        
        if diff_match or commit_match:
            print("This branch should show details!")
        else:
            print("No matches found - this explains why no details are shown")

if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3:
        debug_search(sys.argv[1], sys.argv[2])
    else:
        print("Usage: python debug_test.py <search_string> <branch_pattern>")
        print("Example: python debug_test.py 'uplicate' 'moishe.*'")