# ABOUTME: Integration tests for git-grepper that test the utility with real git commands
# ABOUTME: Tests the interaction between components using actual git repository operations

import pytest
import subprocess
import tempfile
import os
import shutil
from pathlib import Path
from unittest.mock import patch
from main import GitGrepper, Colors, MatchInfo


class TestGitGrepperIntegration:
    
    @pytest.fixture
    def temp_git_repo(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "test_repo"
            repo_path.mkdir()
            
            os.chdir(repo_path)
            
            subprocess.run(['git', 'init'], check=True, capture_output=True)
            subprocess.run(['git', 'config', 'user.name', 'Test User'], check=True)
            subprocess.run(['git', 'config', 'user.email', 'test@example.com'], check=True)
            
            (repo_path / "README.md").write_text("Initial content")
            subprocess.run(['git', 'add', 'README.md'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Initial commit'], check=True)
            
            subprocess.run(['git', 'checkout', '-b', 'feature/test-branch'], check=True)
            (repo_path / "README.md").write_text("Initial content\nAdded feature line")
            subprocess.run(['git', 'add', 'README.md'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Add feature'], check=True)
            
            subprocess.run(['git', 'checkout', '-b', 'feature/another-branch'], check=True)
            (repo_path / "README.md").write_text("Initial content\nAdded feature line\nAnother change")
            subprocess.run(['git', 'add', 'README.md'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Another change'], check=True)
            
            subprocess.run(['git', 'checkout', '-b', 'bugfix/test-fix'], check=True)
            (repo_path / "README.md").write_text("Initial content\nFixed bug here")
            subprocess.run(['git', 'add', 'README.md'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Fix important authentication bug'], check=True)
            
            subprocess.run(['git', 'checkout', 'main'], check=True)
            
            yield str(repo_path)
    
    def test_get_matching_branches_with_real_repo(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        branches = grepper.get_matching_branches(r'feature/.*')
        
        assert 'feature/test-branch' in branches
        assert 'feature/another-branch' in branches
        assert 'bugfix/test-fix' not in branches
        assert 'main' not in branches
    
    def test_get_diff_against_merge_base_with_real_repo(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        diff = grepper.get_diff_against_merge_base('feature/test-branch')
        
        assert 'Added feature line' in diff
        assert '+Added feature line' in diff
    
    def test_search_branches_finds_matches_in_real_repo(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        results = grepper.search_branches('feature line', r'feature/.*', show_progress=False)
        
        assert 'feature/test-branch' in results
        assert 'feature/another-branch' in results
    
    def test_search_branches_filters_non_matches_in_real_repo(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        results = grepper.search_branches('bug', r'feature/.*', show_progress=False)
        
        assert len(results) == 0
    
    def test_search_branches_with_bugfix_pattern(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        results = grepper.search_branches('Fixed', r'bugfix/.*', show_progress=False)
        
        assert 'bugfix/test-fix' in results
        assert len(results) == 1
    
    def test_search_branches_with_no_matching_branches(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        results = grepper.search_branches('anything', r'nonexistent/.*', show_progress=False)
        
        assert len(results) == 0
    
    def test_get_diff_handles_nonexistent_branch(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        diff = grepper.get_diff_against_merge_base('nonexistent-branch')
        
        assert diff == ""
    
    def test_get_commit_messages_with_real_repo(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        commits = grepper.get_commit_messages('bugfix/test-fix')
        
        assert 'Fix important authentication bug' in commits
    
    def test_search_branches_finds_matches_in_commit_messages(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        results = grepper.search_branches('authentication', r'bugfix/.*', show_progress=False)
        
        assert 'bugfix/test-fix' in results
        assert len(results) == 1
    
    def test_search_branches_finds_matches_in_both_diff_and_commits(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        results = grepper.search_branches('feature', r'feature/.*', show_progress=False)
        
        assert 'feature/test-branch' in results
        assert 'feature/another-branch' in results
    
    def test_get_commit_messages_handles_nonexistent_branch(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        commits = grepper.get_commit_messages('nonexistent-branch')
        
        assert commits == ""
    
    def test_extract_matching_lines_integration(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        diff = grepper.get_diff_against_merge_base('feature/test-branch')
        matches = grepper.extract_matching_lines(diff, 'feature', 'feature/test-branch')
        
        # Should find at least one match in the diff
        assert len(matches) > 0
        assert all(match.branch == 'feature/test-branch' for match in matches)
        assert all('feature' in match.line_content.lower() for match in matches)
    
    def test_search_and_display_branches_with_summary_integration(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        with patch('builtins.print') as mock_print:
            results = grepper.search_and_display_branches('feature', r'feature/.*', show_diffs=True, show_progress=False)
            
            assert 'feature/test-branch' in results
            assert 'feature/another-branch' in results
            # Should have printed match details summary
            assert any("=== Match Details ===" in str(call) for call in mock_print.call_args_list)
    
    def test_highlight_pattern_integration(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        result = grepper.highlight_pattern("Added feature line", "feature")
        expected = f"Added {Colors.YELLOW}{Colors.BOLD}feature{Colors.RESET} line"
        assert result == expected
    
    def test_format_diff_line_integration(self, temp_git_repo):
        grepper = GitGrepper(temp_git_repo)
        
        result = grepper.format_diff_line("+Added feature line", "feature")
        expected = f"{Colors.GREEN}+Added {Colors.YELLOW}{Colors.BOLD}feature{Colors.RESET}{Colors.GREEN} line{Colors.RESET}"
        assert result == expected