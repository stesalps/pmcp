# -- Run Qwen Locally in Colab --
# Version: 1.0
# Date: 2025-08-09
#
# == What it does ==
# This script provides a self-contained method to download and run a GGUF-quantized
# Qwen language model directly on a Google Colab GPU. It uses the llama-cpp-python
# library, compiled with CUDA support for maximum performance.
#
# == Features ==
# 1.  **Automatic Dependency Installation**: The script checks for and installs all
#     necessary Python libraries, including `llama-cpp-python` with the required
#     flags for GPU acceleration.
# 2.  **Model Downloading**: It automatically downloads a recommended Qwen model
#     (Qwen2-1.5B-Instruct, Q4_K_M quantization) from the Hugging Face Hub.
# 3.  **Full GPU Offload**: It demonstrates how to load the model with all layers
#     offloaded to the GPU (`n_gpu_layers=-1`), which is the most performant setup.
# 4.  **Simple Inference Example**: The script includes a clear, commented example
#     of how to format a prompt for the model and run a chat completion.
#
# == How to Use in Google Colab ==
# 1.  Ensure your Colab notebook is running on a GPU runtime (Runtime -> Change runtime type).
# 2.  Upload this file (`run_qwen_local.py`) to your Colab environment.
# 3.  In a Colab cell, run the command: !python3 run_qwen_local.py
# 4.  The script will handle the setup and print the model's response to a sample prompt.

import os
import sys
import subprocess

def setup_dependencies():
    """
    Installs required Python packages, ensuring llama-cpp-python is compiled
    with CUDA support for GPU acceleration.
    """
    print("--- Checking and Installing Dependencies ---")
    try:
        # Check if llama_cpp is installed and compiled with CUDA. The easiest way to
        # ensure this is to just run the install command, as checking for the flag
        # programmatically is complex.
        print("Installing/Reinstalling llama-cpp-python with CUDA support...")
        # Using --no-cache-dir to ensure a clean build.
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "llama-cpp-python", "--force-reinstall", "--no-cache-dir", "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cu118"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        print("llama-cpp-python installed successfully.")

        import llama_cpp
        import huggingface_hub
        print("All dependencies are satisfied.")

    except ImportError:
        print("huggingface_hub not found. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "huggingface-hub"], check=True)
        print("huggingface_hub installed successfully.")
    except Exception as e:
        print(f"An error occurred during dependency setup: {e}")
        print("Please ensure you are in a Google Colab environment with a GPU runtime.")
        sys.exit(1)
    print("--- Dependency Setup Complete ---")


def download_model():
    """
    Downloads the specified GGUF model from the Hugging Face Hub.
    """
    from huggingface_hub import hf_hub_download

    model_repo = "Qwen/Qwen2-1.5B-Instruct-GGUF"
    model_filename = "qwen2-1.5b-instruct-q4_k_m.gguf"

    print(f"--- Downloading Model: {model_filename} from {model_repo} ---")

    # Check if model already exists
    if os.path.exists(model_filename):
        print("Model already downloaded.")
        return model_filename

    try:
        model_path = hf_hub_download(
            repo_id=model_repo,
            filename=model_filename,
            local_dir=os.getcwd(), # Download to current directory
            local_dir_use_symlinks=False
        )
        print(f"Model downloaded to: {model_path}")
        return model_path
    except Exception as e:
        print(f"An error occurred during model download: {e}")
        sys.exit(1)


def run_inference(model_path):
    """
    Loads the model with full GPU offload and runs a sample inference.
    """
    from llama_cpp import Llama

    print("--- Loading Model and Running Inference ---")
    try:
        # Load the model with full GPU offload
        # n_gpu_layers=-1 tells llama.cpp to offload all layers to the GPU
        print("Loading model onto GPU... This may take a few minutes.")
        llm = Llama(
          model_path=model_path,
          n_gpu_layers=-1,
          n_ctx=2048,       # The context window size
          verbose=False      # Set to True for detailed loading output
        )
        print("Model loaded successfully!")

        # Qwen2 models use a specific chat template.
        # `create_chat_completion` handles this automatically.
        messages = [
            {"role": "system", "content": "You are a helpful programming assistant."},
            {
                "role": "user",
                "content": "Write a short Python function that calculates the factorial of a number."
            },
        ]

        print("\nUser Prompt:\n> Write a short Python function that calculates the factorial of a number.")

        # Run inference
        output = llm.create_chat_completion(messages=messages)

        # Print the model's response
        response = output['choices'][0]['message']['content']
        print("\nModel Response:\n" + "="*20)
        print(response)
        print("="*20)

    except Exception as e:
        print(f"An error occurred during model inference: {e}")
        sys.exit(1)


if __name__ == "__main__":
    print("Starting local Qwen model execution script.")
    setup_dependencies()
    model_path = download_model()
    run_inference(model_path)
    print("\nScript finished successfully.")
