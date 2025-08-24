# ABOUTME: End-to-end tests for git-grepper that test the complete command-line interface
# ABOUTME: Tests the utility as users would interact with it via command line execution

import pytest
import subprocess
import tempfile
import os
from pathlib import Path
import sys


class TestGitGrepperE2E:
    
    @pytest.fixture
    def temp_git_repo_with_main(self):
        original_cwd = os.getcwd()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir) / "test_repo"
            repo_path.mkdir()
            
            os.chdir(repo_path)
            
            subprocess.run(['git', 'init'], check=True, capture_output=True)
            subprocess.run(['git', 'config', 'user.name', 'Test User'], check=True)
            subprocess.run(['git', 'config', 'user.email', 'test@example.com'], check=True)
            
            (repo_path / "test.txt").write_text("original content")
            subprocess.run(['git', 'add', 'test.txt'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Initial commit'], check=True)
            
            subprocess.run(['git', 'checkout', '-b', 'feature/search-target'], check=True)
            (repo_path / "test.txt").write_text("original content\ntarget_string_here")
            subprocess.run(['git', 'add', 'test.txt'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Add target'], check=True)
            
            subprocess.run(['git', 'checkout', '-b', 'feature/no-match'], check=True)
            (repo_path / "test.txt").write_text("original content\nother content")
            subprocess.run(['git', 'add', 'test.txt'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Add other'], check=True)
            
            subprocess.run(['git', 'checkout', '-b', 'main-feature/with-target'], check=True)
            (repo_path / "test.txt").write_text("original content\ntarget_string_here too")
            subprocess.run(['git', 'add', 'test.txt'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Add target too'], check=True)
            
            subprocess.run(['git', 'checkout', '-b', 'feature/commit-target'], check=True)
            (repo_path / "test.txt").write_text("original content\nno target in diff")
            subprocess.run(['git', 'add', 'test.txt'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Important fix for target_string_here issue'], check=True)
            
            subprocess.run(['git', 'checkout', 'main'], check=True)
            
            try:
                yield str(repo_path)
            finally:
                os.chdir(original_cwd)
    
    def test_e2e_finds_matching_branches(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'target_string_here', r'feature/.*'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'feature/search-target' in result.stdout
        assert 'feature/commit-target' in result.stdout
        assert 'Branches with matching diffs:' in result.stdout
        assert 'Found 4 branches matching pattern' in result.stdout
        assert 'Searching branches...' in result.stdout
        # Check that matches show ✓ MATCH and non-matches show -
        assert '✓ MATCH' in result.stdout
    
    def test_e2e_no_matches_found(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'nonexistent_string', r'feature/.*'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'No branches found with matching diffs.' in result.stdout
        assert 'Found 4 branches matching pattern' in result.stdout
        # Should show all branches checked but none matched
        assert '✓ MATCH' not in result.stdout
    
    def test_e2e_invalid_arguments(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path)
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 1
        assert 'Usage: git-grepper <search_string> <branch_pattern>' in result.stdout
    
    def test_e2e_with_different_pattern(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'target_string_here', r'main-feature/.*'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'main-feature/with-target' in result.stdout
        assert 'feature/search-target' not in result.stdout
    
    def test_e2e_handles_regex_in_branch_pattern(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'target_string_here', r'.*feature.*'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'feature/search-target' in result.stdout
        assert 'feature/commit-target' in result.stdout
        assert 'main-feature/with-target' in result.stdout
        # Status output will show all branches checked
        assert '✓ MATCH' in result.stdout
    
    def test_e2e_no_matching_branch_pattern(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'target_string_here', r'nonexistent/.*'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'No branches found with matching diffs.' in result.stdout
    
    def test_e2e_finds_match_in_commit_message_only(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'Important fix', r'feature/.*'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'feature/commit-target' in result.stdout
        assert 'Branches with matching diffs:' in result.stdout
        assert 'Found 4 branches matching pattern' in result.stdout
        # Should show exactly one match
        assert result.stdout.count('✓ MATCH') == 1
    
    def test_e2e_with_show_diffs_flag(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'target_string_here', r'feature/.*', '--show-diffs'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'feature/search-target' in result.stdout
        assert 'feature/commit-target' in result.stdout
        assert 'Branches with matching diffs:' in result.stdout
        # Should show match details summary when --show-diffs is used
        assert '=== Match Details ===' in result.stdout
    
    def test_e2e_with_short_diffs_flag(self, temp_git_repo_with_main):
        main_py_path = Path(__file__).parent / "main.py"
        
        result = subprocess.run([
            sys.executable, str(main_py_path),
            'target_string_here', r'feature/.*', '-d'
        ], cwd=temp_git_repo_with_main, capture_output=True, text=True)
        
        assert result.returncode == 0
        assert 'feature/search-target' in result.stdout
        assert 'feature/commit-target' in result.stdout
        assert 'Branches with matching diffs:' in result.stdout
        # Should show match details summary when -d is used
        assert '=== Match Details ===' in result.stdout