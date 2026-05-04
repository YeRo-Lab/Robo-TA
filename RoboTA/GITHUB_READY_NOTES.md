# RoboTA GitHub-Ready Notes

This copy has been cleaned for repository upload.

## Required local setup

Set the OpenAI key before running the app:

```powershell
$env:OPENAI_API_KEY="your_key_here"
python run_lab9.py
```

Pepper hardware features require the Pepper-side backend:

```bash
ssh nao@<pepper-ip>
cd /path/to/folder/containing/backend_naoqi.sh
./backend_naoqi.sh run
```

The exact Pepper-side folder path depends on the robot setup.

## Removed from this copy

- Hard-coded OpenAI API key
- `__pycache__/` folders
- `.pyc` files
- Generated `metrics.csv`
- Generated `evaluation_aggregated.csv`
- Generated `nav_state.json`

Those generated files are ignored by `.gitignore` and recreated at runtime as needed.
