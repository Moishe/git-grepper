# ABOUTME: Unit tests for the git-grepper utility that searches git diffs across branches
# ABOUTME: Tests core functionality including branch matching, diff generation, and pattern searching

import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess
from main import GitGrepper, main


class TestGitGrepper:
    
    def test_get_matching_branches_returns_filtered_branches(self):
        grepper = GitGrepper()
        mock_branches = ['feature/test-1', 'feature/test-2', 'main', 'develop']
        
        with patch.object(grepper, '_get_all_branches', return_value=mock_branches):
            result = grepper.get_matching_branches(r'feature/.*')
            assert result == ['feature/test-1', 'feature/test-2']
    
    def test_get_matching_branches_with_no_matches(self):
        grepper = GitGrepper()
        mock_branches = ['main', 'develop']
        
        with patch.object(grepper, '_get_all_branches', return_value=mock_branches):
            result = grepper.get_matching_branches(r'feature/.*')
            assert result == []
    
    def test_get_diff_against_merge_base_returns_diff(self):
        grepper = GitGrepper()
        expected_diff = "+added line\n-removed line"
        
        with patch.object(grepper, '_run_git_command', side_effect=[
            "abc123",  # merge-base result
            expected_diff  # diff result
        ]):
            result = grepper.get_diff_against_merge_base('feature/test')
            assert result == expected_diff
    
    def test_search_pattern_in_diff_finds_match(self):
        grepper = GitGrepper()
        diff_content = "+added some code\n-removed old code\n+more additions"
        
        result = grepper.search_pattern_in_diff("added", diff_content)
        assert result is True
    
    def test_search_pattern_in_diff_no_match(self):
        grepper = GitGrepper()
        diff_content = "+some code\n-other code"
        
        result = grepper.search_pattern_in_diff("missing", diff_content)
        assert result is False
    
    def test_get_commit_messages_returns_messages(self):
        grepper = GitGrepper()
        expected_commits = "Fix bug in authentication\nAdd new feature"
        
        with patch.object(grepper, '_run_git_command', side_effect=[
            "abc123",  # merge-base result
            expected_commits  # log result
        ]):
            result = grepper.get_commit_messages('feature/test')
            assert result == expected_commits
    
    def test_search_pattern_in_commits_finds_match(self):
        grepper = GitGrepper()
        commit_messages = "Fix bug in authentication\nAdd new feature\nUpdate documentation"
        
        result = grepper.search_pattern_in_commits("authentication", commit_messages)
        assert result is True
    
    def test_search_pattern_in_commits_no_match(self):
        grepper = GitGrepper()
        commit_messages = "Fix bug in code\nAdd new feature"
        
        result = grepper.search_pattern_in_commits("missing", commit_messages)
        assert result is False
    
    def test_search_branches_returns_matching_branches_from_diff(self):
        grepper = GitGrepper()
        
        with patch.object(grepper, 'get_matching_branches', return_value=['feature/test-1', 'feature/test-2']):
            with patch.object(grepper, 'get_diff_against_merge_base', side_effect=[
                "+added target string\n",
                "+different content\n"
            ]):
                with patch.object(grepper, 'get_commit_messages', side_effect=[
                    "Some commit message",
                    "Another commit message"
                ]):
                    with patch.object(grepper, 'search_pattern_in_diff', side_effect=[True, False]):
                        with patch.object(grepper, 'search_pattern_in_commits', side_effect=[False, False]):
                            result = grepper.search_branches("target", r'feature/.*', show_progress=False)
                            assert result == ['feature/test-1']
    
    def test_search_branches_returns_matching_branches_from_commits(self):
        grepper = GitGrepper()
        
        with patch.object(grepper, 'get_matching_branches', return_value=['feature/test-1', 'feature/test-2']):
            with patch.object(grepper, 'get_diff_against_merge_base', side_effect=[
                "+some content\n",
                "+different content\n"
            ]):
                with patch.object(grepper, 'get_commit_messages', side_effect=[
                    "Fix target issue",
                    "Another commit message"
                ]):
                    with patch.object(grepper, 'search_pattern_in_diff', side_effect=[False, False]):
                        with patch.object(grepper, 'search_pattern_in_commits', side_effect=[True, False]):
                            result = grepper.search_branches("target", r'feature/.*', show_progress=False)
                            assert result == ['feature/test-1']
    
    def test_search_branches_returns_matching_branches_from_both(self):
        grepper = GitGrepper()
        
        with patch.object(grepper, 'get_matching_branches', return_value=['feature/test-1', 'feature/test-2']):
            with patch.object(grepper, 'get_diff_against_merge_base', side_effect=[
                "+target in diff\n",
                "+different content\n"
            ]):
                with patch.object(grepper, 'get_commit_messages', side_effect=[
                    "Some commit message",
                    "Fix target in commit"
                ]):
                    result = grepper.search_branches("target", r'feature/.*', show_progress=False)
                    assert 'feature/test-1' in result
                    assert 'feature/test-2' in result
                    assert len(result) == 2
    
    def test_run_git_command_success(self):
        grepper = GitGrepper()
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.stdout = "output"
            mock_run.return_value.returncode = 0
            
            result = grepper._run_git_command(['status'])
            assert result == "output"
            mock_run.assert_called_once_with(
                ['git', 'status'],
                capture_output=True,
                text=True,
                cwd=None
            )
    
    def test_run_git_command_failure(self):
        grepper = GitGrepper()
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value.returncode = 1
            mock_run.return_value.stderr = "error message"
            
            with pytest.raises(subprocess.CalledProcessError):
                grepper._run_git_command(['invalid'])
    
    def test_get_all_branches_parses_output(self):
        grepper = GitGrepper()
        local_output = "  main\n  feature/test\n* develop"
        remote_output = "  origin/feature\n  origin/main"
        
        with patch.object(grepper, '_run_git_command', side_effect=[local_output, remote_output]):
            result = grepper._get_all_branches()
            expected = ['main', 'feature/test', 'develop', 'origin/feature', 'origin/main']
            assert result == expected


class TestMainFunction:
    
    def test_main_with_valid_args(self):
        test_args = ['git-grepper', 'search_string', 'branch_pattern']
        
        with patch('sys.argv', test_args):
            with patch('main.GitGrepper') as MockGrepper:
                mock_instance = MockGrepper.return_value
                mock_instance.search_branches.return_value = ['feature/test']
                
                with patch('builtins.print') as mock_print:
                    main()
                    
                mock_instance.search_branches.assert_called_once_with('search_string', 'branch_pattern')
                mock_print.assert_called()
    
    def test_search_branches_with_progress_output(self):
        grepper = GitGrepper()
        
        with patch.object(grepper, 'get_matching_branches', return_value=['feature/test-1', 'feature/test-2']):
            with patch.object(grepper, 'get_diff_against_merge_base', side_effect=["diff1", "diff2"]):
                with patch.object(grepper, 'get_commit_messages', side_effect=["msg1", "msg2"]):
                    with patch.object(grepper, 'search_pattern_in_diff', side_effect=[True, False]):
                        with patch.object(grepper, 'search_pattern_in_commits', side_effect=[False, False]):
                            with patch('builtins.print') as mock_print:
                                result = grepper.search_branches("target", r'feature/.*', show_progress=True)
                                
                                assert result == ['feature/test-1']
                                assert mock_print.call_count >= 4  # Header + progress messages
                                mock_print.assert_any_call("Found 2 branches matching pattern 'feature/.*'")
                                mock_print.assert_any_call("Searching branches...")
    
    def test_main_with_insufficient_args(self):
        test_args = ['git-grepper']
        
        with patch('sys.argv', test_args):
            with patch('builtins.print') as mock_print:
                with pytest.raises(SystemExit):
                    main()
                mock_print.assert_called_with("Usage: git-grepper <search_string> <branch_pattern>")