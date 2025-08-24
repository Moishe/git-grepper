# git-grepper

A command-line utility that searches for patterns within git diffs and commit messages across branches. This tool helps you find branches containing specific code changes or commit messages by searching through their diffs against the merge-base and their commit history.

## Usage

```bash
python main.py <search_string> <branch_pattern>
```

### Parameters

- `search_string`: The text pattern to search for within git diffs and commit messages
- `branch_pattern`: A regex pattern to match branch names

### Examples

Find branches with "feature/" prefix that contain "API" in their diffs or commit messages:
```bash
python main.py "API" "feature/.*"
```

Search for bugfix branches that mention "deprecated" in code changes or commits:
```bash
python main.py "deprecated" "bugfix/.*"
```

Find any branch containing database-related changes or commit messages:
```bash
python main.py "database" ".*"
```

Search for specific function changes in development branches:
```bash
python main.py "def calculate_total" "dev/.*"
```

Find branches with authentication-related commits (useful for security audits):
```bash
python main.py "authentication" ".*"
```

Search for branches that mention bug fixes in commit messages:
```bash
python main.py "fix bug" "feature/.*"
```

## How It Works

1. **Branch Discovery**: Finds all branches (local and remote) matching the regex pattern
2. **Merge Base**: Calculates the merge-base between each branch and the current HEAD
3. **Content Extraction**: 
   - Creates a diff between the merge-base and the branch
   - Extracts commit messages from the branch (since the merge-base)
4. **Pattern Search**: Searches for the target string within:
   - Diff content (code changes)
   - Commit messages
5. **Results**: Returns all branches where the pattern was found in either diffs or commit messages

## Output

When matches are found:
```
Branches with matching diffs:
  feature/user-authentication
  feature/api-improvements
```

When no matches are found:
```
No branches found with matching diffs.
```

## Installation & Setup

This project uses `uv` for dependency management:

```bash
# Install dependencies
uv pip install -r requirements.txt

# Run tests
uv run pytest
```

## Testing

The project includes comprehensive test coverage:
- **Unit Tests**: Mock-based testing of individual components
- **Integration Tests**: Real git repository testing
- **End-to-End Tests**: Full command-line interface testing

Run all tests:
```bash
uv run pytest -v
```

## Requirements

- Python 3.11+
- Git (must be available in PATH)
- A git repository (the tool must be run from within a git repo)

