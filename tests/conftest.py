import sys
import warnings
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

# st.cache_data warns when used outside a running Streamlit server; harmless in tests.
warnings.filterwarnings("ignore", message=".*No runtime found.*")
