from dotenv import load_dotenv
load_dotenv()

import sys
from graph import build_graph

def main():
    app = build_graph()
    final_state = app.invoke({"file_path": "data/sample_resume.pdf"})
    print(final_state["result"])

if __name__ == "__main__":
    main()