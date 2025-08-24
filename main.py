# ABOUTME: Command-line utility that searches for patterns in git diffs across branches
# ABOUTME: Finds branches matching a regex and searches their diffs against merge-base for a given string

import sys
import subprocess
import re
from typing import List


class GitGrepper:
    
    def __init__(self, repo_path=None):
        self.repo_path = repo_path
    
    def _run_git_command(self, args: List[str]) -> str:
        result = subprocess.run(
            ['git'] + args,
            capture_output=True,
            text=True,
            cwd=self.repo_path
        )
        
        if result.returncode != 0:
            raise subprocess.CalledProcessError(
                result.returncode, 
                ['git'] + args, 
                stderr=result.stderr
            )
        
        return result.stdout.strip()
    
    def _get_all_branches(self) -> List[str]:
        output = self._run_git_command(['branch', '-a'])
        branches = []
        for line in output.split('\n'):
            branch = line.strip().lstrip('* ').strip()
            if branch and not branch.startswith('remotes/'):
                branches.append(branch)
        
        remote_output = self._run_git_command(['branch', '-r'])
        for line in remote_output.split('\n'):
            branch = line.strip()
            if branch and not branch.startswith('origin/HEAD'):
                branches.append(branch)
        
        return branches
    
    def get_matching_branches(self, pattern: str) -> List[str]:
        all_branches = self._get_all_branches()
        regex = re.compile(pattern)
        return [branch for branch in all_branches if regex.search(branch)]
    
    def get_diff_against_merge_base(self, branch: str) -> str:
        try:
            merge_base = self._run_git_command(['merge-base', 'HEAD', branch])
            diff = self._run_git_command(['diff', merge_base, branch])
            return diff
        except subprocess.CalledProcessError:
            return ""
    
    def get_commit_messages(self, branch: str) -> str:
        try:
            merge_base = self._run_git_command(['merge-base', 'HEAD', branch])
            commits = self._run_git_command(['log', '--format=%s', f'{merge_base}..{branch}'])
            return commits
        except subprocess.CalledProcessError:
            return ""
    
    def search_pattern_in_diff(self, pattern: str, diff_content: str) -> bool:
        return pattern in diff_content
    
    def search_pattern_in_commits(self, pattern: str, commit_messages: str) -> bool:
        return pattern in commit_messages
    
    def search_branches(self, search_string: str, branch_pattern: str, show_progress: bool = True) -> List[str]:
        matching_branches = self.get_matching_branches(branch_pattern)
        results = []
        
        if show_progress and matching_branches:
            print(f"Found {len(matching_branches)} branches matching pattern '{branch_pattern}'")
            print("Searching branches...")
        
        for i, branch in enumerate(matching_branches, 1):
            if show_progress:
                print(f"  [{i}/{len(matching_branches)}] Checking {branch}...", end='', flush=True)
            
            diff = self.get_diff_against_merge_base(branch)
            commits = self.get_commit_messages(branch)
            
            if (self.search_pattern_in_diff(search_string, diff) or 
                self.search_pattern_in_commits(search_string, commits)):
                results.append(branch)
                if show_progress:
                    print(" ✓ MATCH")
            else:
                if show_progress:
                    print(" -")
        
        return results


def main():
    if len(sys.argv) != 3:
        print("Usage: git-grepper <search_string> <branch_pattern>")
        sys.exit(1)
    
    search_string = sys.argv[1]
    branch_pattern = sys.argv[2]
    
    grepper = GitGrepper()
    matching_branches = grepper.search_branches(search_string, branch_pattern)
    
    print()  # Add blank line after progress output
    if matching_branches:
        print("Branches with matching diffs:")
        for branch in matching_branches:
            print(f"  {branch}")
    else:
        print("No branches found with matching diffs.")


if __name__ == "__main__":
    main()
