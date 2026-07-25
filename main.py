# main.py
from dotenv import load_dotenv
from graph import build_graph

load_dotenv()

def main():
    app = build_graph()
    final_state = app.invoke({"file_path": "data/sample_resume.pdf"})
    print(final_state["result"])

if __name__ == "__main__":
    main()