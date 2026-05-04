
#!/usr/bin/env python3
import runpy
from pathlib import Path

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).with_name('Nav-SysController.py')), run_name='__main__')
