# -- Qwen-Code Gradio Interface --
# Version: 1.0
# Date: 2025-08-09
#
# == What it does ==
# This script creates a user-friendly web interface using Gradio to interact with the
# `qwen-code` command-line tool. It is designed to be uploaded and run in a single
# Google Colab cell.
#
# == Features ==
# 1.  **Automatic Setup**: On the first run, the script installs all necessary
#     dependencies, including Gradio, Node.js, and the `qwen-code` npm package.
# 2.  **Interactive Command-Line**: Provides a textbox to send commands to `qwen-code`
#     and a separate area to view the output, simulating a terminal experience.
# 3.  **OAuth Authentication Support**: The interface includes instructions on how to
#     complete the one-time OAuth authentication required by `qwen-code`. The output
#     box will display the authentication URL for you to open in a new tab.
# 4.  **Dynamic File Editor**: The script intelligently parses the output of `qwen-code`.
#     If it detects a reference to a local markdown file (e.g., "I have updated README.md"),
#     it will automatically open an editor with that file's content, allowing you to
#     review or modify it directly within the interface.
# 5.  **Answers to Your Questions**: Includes a section that prints clear answers to your
#     questions about the model's capabilities, such as how to guide its coding process,
#     give it tools, and understand its usage limits.
#
# == How to Use in Google Colab ==
# 1.  Upload this file (`qwen_gradio_interface.py`) to your Colab environment.
# 2.  In a Colab cell, run the command: !python3 qwen_gradio_interface.py
# 3.  The script will print a public Gradio URL. Click on it to open the interface.

import subprocess
import os
import sys
import re
import threading
from queue import Queue, Empty

# --- Dependency and Environment Setup ---

def setup_environment():
    """
    Checks for and installs Node.js and qwen-code if they are not already installed.
    This function is designed to be idempotent.
    """
    print("--- Starting Environment Setup ---")

    # 1. Install Gradio
    try:
        import gradio as gr
        print("Gradio is already installed.")
    except ImportError:
        print("Installing Gradio...")
        subprocess.run([sys.executable, "-m", "pip", "install", "gradio"], check=True)
        print("Gradio installed successfully.")

    # 2. Check for Node.js
    node_path = "/usr/local/bin/node"
    if os.path.exists(node_path):
        print(f"Node.js found at {node_path}.")
    else:
        print("Node.js not found. Installing...")
        # A reliable way to install Node.js in Colab
        subprocess.run("npm install -g n && n lts && npm install -g @qwen-code/qwen-code@latest", shell=True, check=True)
        print("Node.js and qwen-code installed successfully.")

    # 3. Add node to path if not already there
    npm_path = "/usr/local/bin"
    if npm_path not in os.environ['PATH']:
        os.environ['PATH'] = f"{npm_path}:{os.environ['PATH']}"
        print("Added Node binary path to environment.")

    print("--- Environment Setup Complete ---")

# --- Answers to Your Questions ---

def print_user_questions():
    """Prints answers to the user's specific questions."""
    print("\n\n--- Answers to Your Questions about Qwen-Code ---")

    print("\n❓ How do we change its course as it’s coding?")
    print("You can steer Qwen-Code interactively. If you don't like its direction, you can interrupt it (Ctrl+C in a real terminal, or just give a new command in this interface) and provide a more specific instruction. For example, if it's writing a function the wrong way, you can say: 'Stop. Refactor the previous function but use a for loop instead of recursion.' Being direct and clear is key.")

    print("\n❓ Can we give it tools? How?")
    print("The `qwen-code` command-line tool itself is the primary tool. It is designed to interact with your filesystem, git repository, and other command-line utilities. You grant it these capabilities by running it in your project's directory. For more advanced, custom tools (like calling a specific API), you would typically wrap `qwen-code` in a larger script. You could have it generate code that calls your tool, and then execute that code.")

    print("\n❓ Are there usage limits?")
    print("Yes, there are usage limits, which depend on how you authenticate:")
    print("  - **Qwen OAuth (Recommended & Free)**: This gives you a generous free tier of 2,000 requests per day and a rate limit of 60 requests per minute. This is the default method this script helps you use.")
    print("  - **API Keys (OpenAI-compatible)**: If you use an API key from a provider like OpenRouter or Alibaba Cloud, the limits are set by that provider. OpenRouter, for example, has a free tier but you will be charged after exceeding it.")
    print("--------------------------------------------------\n")


# --- Core Application Logic ---

def run_qwen_command(command, history):
    """
    Runs the qwen command in a subprocess and captures its output in real-time.
    Handles the initial authentication flow.
    """
    full_command = f'qwen "{command}"'
    history += f"\n> {command}\n"

    # Use Popen for non-blocking process execution
    process = subprocess.Popen(
        full_command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        universal_newlines=True
    )

    output = ""
    for line in process.stdout:
        output += line
        # Yield intermediate results to update the Gradio UI in real-time
        yield history + output, None, gr.update(visible=False), gr.update(visible=False)

    process.wait()

    history += output

    # After the command is fully executed, parse the output for a filename
    # A simple regex to find markdown files mentioned in the output
    match = re.search(r'([a-zA-Z0-9_\-\/]+\.md)', output)

    if match:
        filename = match.group(1)
        if os.path.exists(filename):
            print(f"Detected reference to '{filename}'. Loading for editing.")
            with open(filename, 'r', encoding='utf-8') as f:
                file_content = f.read()
            # Return updates to make the editor visible
            yield history, filename, gr.update(value=file_content, visible=True), gr.update(visible=True)
        else:
            print(f"Detected reference to '{filename}', but it does not exist.")
            yield history, None, gr.update(visible=False), gr.update(visible=False)
    else:
        # No file detected, ensure editor is hidden
        yield history, None, gr.update(visible=False), gr.update(visible=False)


def save_file_content(filename, content):
    """Saves the provided content to the specified file."""
    if not filename:
        return "Error: No file to save."
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"File '{filename}' saved successfully.")
        return f"✅ Successfully saved '{filename}'!"
    except Exception as e:
        print(f"Error saving file: {e}")
        return f"❌ Error saving file: {e}"

# --- Gradio Interface ---

def build_gradio_app():
    """Builds and returns the Gradio application."""
    with gr.Blocks(theme=gr.themes.Soft()) as app:
        gr.Markdown("# 🤖 Qwen-Code Interactive Interface")
        gr.Markdown(
            "**Welcome!** This interface allows you to interact with the `qwen-code` agent.  \n"
            "**First-Time Setup:** The first time you run a command, `qwen-code` will ask you to authenticate. "
            "Copy the URL from the output box below into a new browser tab and log in. After that, you're all set!  \n"
            "**File Editing:** If `qwen-code` mentions a markdown file in its response, an editor will automatically appear."
        )

        with gr.Row():
            command_input = gr.Textbox(
                label="Enter your command for Qwen-Code",
                placeholder="e.g., 'Create a new python file named app.py with a basic flask server'",
                scale=4
            )
            submit_button = gr.Button("▶️ Run Command", variant="primary", scale=1)

        output_display = gr.Textbox(
            label="Qwen-Code Output",
            lines=15,
            interactive=False,
            autoscroll=True
        )

        # Hidden state to store the filename for the editor
        editing_file = gr.State(None)

        # Hidden file editor that will be made visible when needed
        with gr.Column(visible=False) as editor_col:
            gr.Markdown("### 📝 File Editor")
            file_editor = gr.Textbox(lines=20, label="Edit File Content", interactive=True)
            save_button = gr.Button("💾 Save File", variant="primary")
            save_status = gr.Markdown()

        # Event Handlers
        submit_button.click(
            fn=run_qwen_command,
            inputs=[command_input, output_display],
            outputs=[output_display, editing_file, file_editor, editor_col],
        )

        save_button.click(
            fn=save_file_content,
            inputs=[editing_file, file_editor],
            outputs=[save_status]
        )

        command_input.submit(
            fn=run_qwen_command,
            inputs=[command_input, output_display],
            outputs=[output_display, editing_file, file_editor, editor_col],
        )

    return app

# --- Main Execution ---

if __name__ == "__main__":
    setup_environment()
    print_user_questions()

    # Need to import gradio after setup ensures it's installed
    import gradio as gr

    app = build_gradio_app()
    app.launch(share=True, debug=True)
