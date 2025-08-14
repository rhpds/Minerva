# Requirements Document

## Application Overview

`minerva` is a Python-based CLI tool which uses LangGraph to create a very simple workflow processing JSON errors from Red Hat Ansible Automation Controllers by passing them to an LLM with a systems prompt for diagnosis

## Requirements 

### Requirement 1.0 Setup the repository and basic python dependencies 

**User Story:** As a technical end user and developer I want a well maintained Python repo which is simple to:

- Clone the directory
- Follow the basic README documented steps to:
  - Create the local venv via `uv` or `python3.13 -m venv`
  - Install the requirements
  - Start using, developing, or testing the `minerva`

**Tasks:**

- Read ALL the rules files in `.cursor/rules/` for guidelines and context
- Created a well structured `.gitignore` for a Python based repository
- Created or maintain the `pyproject.toml` with:
  - `python3.13`
  - `uv` used throughout
  - Proper package discovery and entry points
- Created README.md and populate it

**Status:** ✅ **COMPLETED** - All tasks implemented successfully:
- ✅ Read all rules files in `.cursor/rules/` for guidelines and context
- ✅ Created well-structured `.gitignore` for Python repository
- ✅ Updated `pyproject.toml` with Python 3.13, `uv` support, and proper package discovery
- ✅ Created comprehensive README.md with installation and usage instructions
- ✅ Implemented functional CLI interface with `minerva` command
- ✅ Package structure follows src/ layout with proper entry points

### Requirement 1.1 Create the ErrorEvent Pydantic BaseModel

**User Story:** As the developer, I will frequently work with ErrorEvents and need structured outputs from the LLM for consistency and accuracy.

**Tasks:**

- Created the ErrorTask BaseModel in `./src/minerva/basemodels.py`
```python
original_error_task: Dict[str, Any] = Field(..., description="The Original unnormalized error task")
```
- Created the ErrorDiagnosis BaseModel in `./src/minerva/basemodels.py`
```python
    diagnosis: str = Field(
        ...,
        description="The LLM's best effort diagnosis of the error"
    )
    confidence: int = Field(
        ...,
        ge=0,
        le=9,
        description="Confidence level in the diagnosis on a scale of 0-9, higher is better"
    )
```

**Status:** ✅ **COMPLETED** - All tasks implemented successfully:
- ✅ Created `src/minerva/basemodels.py` with both Pydantic BaseModels
- ✅ Implemented ErrorTask BaseModel with `original_error_task` field
- ✅ Implemented ErrorDiagnosis BaseModel with `diagnosis` and `confidence` fields
- ✅ Validated models with sample error data - all validation working correctly
- ✅ Follows Pydantic V2 standards as specified in project rules

### Requirement 1.2 Enable Minerva to load json error file(s)

**User Story:** As the DevOps Engineer I need to be able to load a single error file in json format, or an entire directory

**Tasks:**

- Create a `--error-file <filename>` CLI argument for the existing `diagnose` command that loads the file into an instance of the `ErrorTask` Base Model
- Create a `--error-directory <directory name>` CLI argument for the existing `diagnose` command which loops through all `.json` files 1 by 1
  - Only use a single instance of `ErrorTask` (reuse the same ErrorTask object, updating its `original_error_task` data for each file)
    - Load the error from each JSON file
    - Print the filename
    - Demonstrate that the loading works (validation only)
- Error handling requirements:
  - Bad JSON files should not cause the program to exit
  - Output error messages gracefully for invalid files
  - Continue processing remaining files in directory mode
  - Only process `.json` files in directory mode

**Expected Usage:**
```bash
# Load single file
minerva diagnose --error-file events/1364477456.json

# Load directory of files  
minerva diagnose --error-directory events/
```

**Status:** ✅ **COMPLETED** - All tasks implemented successfully:
- ✅ Added `--error-file <filename>` CLI option to diagnose command
- ✅ Added `--error-directory <directory>` CLI option to diagnose command  
- ✅ Single ErrorTask instance reused for memory efficiency
- ✅ Directory mode only processes `.json` files
- ✅ Graceful error handling - bad JSON files don't crash program
- ✅ Error messages displayed for invalid files
- ✅ Processing continues through all files in directory mode
- ✅ Filename printed for each processed file
- ✅ Verbose mode shows event ID and type information
- ✅ Backward compatibility maintained with original path argument
- ✅ Comprehensive testing completed with all scenarios