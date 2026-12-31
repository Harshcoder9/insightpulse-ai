import os


def get_ollama_num_gpu() -> int:
    value = os.getenv("OLLAMA_NUM_GPU", "0")
    try:
        num_gpu = int(value)
    except ValueError as error:
        raise ValueError("OLLAMA_NUM_GPU must be a non-negative integer.") from error

    if num_gpu < 0:
        raise ValueError("OLLAMA_NUM_GPU must be a non-negative integer.")

    return num_gpu
