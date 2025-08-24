# ABOUTME: Command-line utility that searches for patterns in git diffs across branches
# ABOUTME: Finds branches matching a regex and searches their diffs against merge-base for a given string

import sys
import subprocess
import re
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass


class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    RESET = '\033[0m'
    
    @classmethod
    def disable(cls):
        cls.RED = cls.GREEN = cls.YELLOW = cls.BLUE = ''
        cls.MAGENTA = cls.CYAN = cls.WHITE = cls.BOLD = ''
        cls.UNDERLINE = cls.RESET = ''


@dataclass
class MatchInfo:
    branch: str
    filename: str
    line_content: str
    line_type: str  # 'added', 'removed', 'context', 'filename', 'commit'
    match_text: str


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
    
    def extract_matching_lines(self, diff: str, pattern: str, branch: str) -> List[MatchInfo]:
        matches = []
        current_file = None
        
        if not diff.strip():
            return matches
        
        lines = diff.split('\n')
        for line in lines:
            # Track current file being processed
            if line.startswith('diff --git'):
                # Extract filename from: diff --git a/path/to/file b/path/to/file
                parts = line.split()
                if len(parts) >= 4:
                    current_file = parts[3][2:] if parts[3].startswith('b/') else parts[3]
            elif line.startswith('+++'):
                # Alternative way to get filename: +++ b/path/to/file
                if line.startswith('+++ b/'):
                    current_file = line[6:]  # Remove '+++ b/' prefix
                elif line.startswith('+++ ') and not line.startswith('+++ /dev/null'):
                    current_file = line[4:]  # Remove '+++ ' prefix
            
            # Check for matches in added/removed lines
            if current_file and pattern.lower() in line.lower():
                if line.startswith('+') and not line.startswith('+++'):
                    matches.append(MatchInfo(
                        branch=branch,
                        filename=current_file,
                        line_content=line[1:].strip(),  # Remove + prefix
                        line_type='added',
                        match_text=pattern
                    ))
                elif line.startswith('-') and not line.startswith('---'):
                    matches.append(MatchInfo(
                        branch=branch,
                        filename=current_file,
                        line_content=line[1:].strip(),  # Remove - prefix
                        line_type='removed',
                        match_text=pattern
                    ))
                elif line.startswith(' ') and pattern.lower() in line.lower():
                    # Context lines (unchanged lines that contain the pattern)
                    matches.append(MatchInfo(
                        branch=branch,
                        filename=current_file,
                        line_content=line[1:].strip(),  # Remove space prefix
                        line_type='context',
                        match_text=pattern
                    ))
            
            # Also check if the filename itself contains the pattern
            if current_file and pattern.lower() in current_file.lower():
                # Don't duplicate if we already found this filename
                existing_filenames = [m.filename for m in matches if m.filename == current_file and m.line_type == 'filename']
                if not existing_filenames:
                    matches.append(MatchInfo(
                        branch=branch,
                        filename=current_file,
                        line_content=f"Filename contains pattern: {current_file}",
                        line_type='filename',
                        match_text=pattern
                    ))
        
        return matches
    
    def extract_matching_commits(self, commits: str, pattern: str, branch: str) -> List[MatchInfo]:
        matches = []
        
        commit_lines = [line for line in commits.split('\n') if line.strip()]
        for commit_line in commit_lines:
            if pattern.lower() in commit_line.lower():
                matches.append(MatchInfo(
                    branch=branch,
                    filename='',  # No filename for commits
                    line_content=commit_line.strip(),
                    line_type='commit',
                    match_text=pattern
                ))
        
        return matches
    
    def highlight_pattern(self, text: str, pattern: str) -> str:
        if not pattern or pattern not in text:
            return text
        
        def highlight_match(match):
            return f"{Colors.YELLOW}{Colors.BOLD}{match.group(0)}{Colors.RESET}"
        
        escaped_pattern = re.escape(pattern)
        return re.sub(escaped_pattern, highlight_match, text, flags=re.IGNORECASE)
    
    def format_diff_line(self, line: str, pattern: str) -> str:
        if line.startswith('+'):
            colored_line = f"{Colors.GREEN}{line}{Colors.RESET}"
            return self.highlight_pattern(colored_line, pattern)
        elif line.startswith('-'):
            colored_line = f"{Colors.RED}{line}{Colors.RESET}"
            return self.highlight_pattern(colored_line, pattern)
        elif line.startswith('@@'):
            return f"{Colors.CYAN}{line}{Colors.RESET}"
        elif line.startswith('diff --git') or line.startswith('index'):
            return f"{Colors.BOLD}{line}{Colors.RESET}"
        else:
            return self.highlight_pattern(line, pattern)
    
    def display_diff(self, branch: str, diff: str, pattern: str):
        if not diff.strip():
            return
            
        print(f"\n{Colors.BOLD}{Colors.BLUE}=== Diff for {branch} ==={Colors.RESET}")
        
        lines = diff.split('\n')
        for line in lines:
            formatted_line = self.format_diff_line(line, pattern)
            print(formatted_line)
    
    def display_commits(self, branch: str, commits: str, pattern: str):
        if not commits.strip():
            return
            
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}=== Commit messages for {branch} ==={Colors.RESET}")
        
        commit_lines = [line for line in commits.split('\n') if line.strip()]
        for commit_line in commit_lines:
            highlighted = self.highlight_pattern(commit_line, pattern)
            print(f"  • {highlighted}")
    
    def display_matches_summary(self, all_matches: List[MatchInfo]):
        if not all_matches:
            return
            
        print(f"\n{Colors.BOLD}=== Match Details ==={Colors.RESET}")
        
        # Group by branch
        by_branch = {}
        for match in all_matches:
            if match.branch not in by_branch:
                by_branch[match.branch] = []
            by_branch[match.branch].append(match)
        
        for branch, matches in by_branch.items():
            print(f"\n{Colors.BOLD}{Colors.BLUE}{branch}:{Colors.RESET}")
            
            for match in matches:
                if match.line_type == 'commit':
                    # Commit messages
                    highlighted = self.highlight_pattern(match.line_content, match.match_text)
                    print(f"  {Colors.MAGENTA}[commit]{Colors.RESET} {highlighted}")
                elif match.line_type == 'filename':
                    # Filename matches
                    highlighted = self.highlight_pattern(match.line_content, match.match_text)
                    print(f"  {Colors.YELLOW}[file]{Colors.RESET} {highlighted}")
                else:
                    # Code changes (added, removed, context)
                    highlighted = self.highlight_pattern(match.line_content, match.match_text)
                    if match.line_type == 'added':
                        symbol = f"{Colors.GREEN}+{Colors.RESET}"
                    elif match.line_type == 'removed':
                        symbol = f"{Colors.RED}-{Colors.RESET}"
                    else:  # context
                        symbol = f"{Colors.WHITE}={Colors.RESET}"
                    
                    filename = f"{Colors.CYAN}{match.filename}{Colors.RESET}"
                    print(f"  {symbol} {filename}: {highlighted}")
    
    def search_and_display_branches(self, search_string: str, branch_pattern: str, 
                                   show_diffs: bool = False, show_progress: bool = True, debug: bool = False) -> List[str]:
        matching_branches = self.get_matching_branches(branch_pattern)
        results = []
        all_matches = []
        
        if show_progress and matching_branches:
            print(f"Found {len(matching_branches)} branches matching pattern '{branch_pattern}'")
            print("Searching branches...")
        
        for i, branch in enumerate(matching_branches, 1):
            if show_progress:
                print(f"  [{i}/{len(matching_branches)}] Checking {branch}...", end='', flush=True)
            
            diff = self.get_diff_against_merge_base(branch)
            commits = self.get_commit_messages(branch)
            
            diff_match = self.search_pattern_in_diff(search_string, diff)
            commit_match = self.search_pattern_in_commits(search_string, commits)
            
            if diff_match or commit_match:
                results.append(branch)
                if show_progress:
                    print(" ✓ MATCH")
                
                # Collect match details for summary
                if show_diffs:
                    if diff_match:
                        diff_matches = self.extract_matching_lines(diff, search_string, branch)
                        all_matches.extend(diff_matches)
                        if debug:
                            print(f"\n[DEBUG] Found {len(diff_matches)} diff matches in {branch}")
                    if commit_match:
                        commit_matches = self.extract_matching_commits(commits, search_string, branch)
                        all_matches.extend(commit_matches)
                        if debug:
                            print(f"[DEBUG] Found {len(commit_matches)} commit matches in {branch}")
                    if debug and not diff_matches and not commit_matches:
                        print(f"[DEBUG] No line/commit matches found for {branch}, but branch matched overall search")
            else:
                if show_progress:
                    print(" -")
        
        # Display summary at the end
        if show_diffs:
            if all_matches:
                self.display_matches_summary(all_matches)
            else:
                # Debug: let user know why no details are shown
                if results:
                    print(f"\n{Colors.YELLOW}Note: Branches found but no specific line matches for pattern '{search_string}' in diffs or commits.{Colors.RESET}")
                    print(f"{Colors.YELLOW}This may happen if the pattern matches in filenames, context lines, or other non-diff content.{Colors.RESET}")
        
        return results
    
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
    args = sys.argv[1:]
    
    if len(args) < 2 or len(args) > 3:
        print("Usage: git-grepper <search_string> <branch_pattern> [--show-diffs]")
        print("       git-grepper <search_string> <branch_pattern> [-d]")
        sys.exit(1)
    
    search_string = args[0]
    branch_pattern = args[1]
    show_diffs = len(args) == 3 and args[2] in ['--show-diffs', '-d']
    
    # Disable colors if output is not a terminal
    if not sys.stdout.isatty():
        Colors.disable()
    
    grepper = GitGrepper()
    matching_branches = grepper.search_and_display_branches(search_string, branch_pattern, show_diffs)
    
    print()  # Add blank line after progress/diff output
    if matching_branches:
        print(f"{Colors.BOLD}Branches with matching diffs:{Colors.RESET}")
        for branch in matching_branches:
            print(f"  {Colors.GREEN}{branch}{Colors.RESET}")
    else:
        print("No branches found with matching diffs.")


if __name__ == "__main__":
    main()
