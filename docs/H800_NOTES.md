# H800 environment notes

**English** · [简体中文](H800_NOTES.zh-CN.md)

The H800 reference stack uses PyTorch 2.8.0, torchvision 0.23.0, transformers 5.5.4 and ms-swift 4.6.1. The source release records successful single-H800 SFT and eight-H800 DPO runs. It also records an intermittent child-process exit during eight-H800 SFT preprocessing. [H800 requirements](../requirements-h800.txt)

- For ms-swift 4.6.1, the reference environment pairs datasets 4.8.4 with pyarrow 21.0.0. Qwen3-VL training also imports qwen-vl-utils and msgspec.
- If PyTorch reports that NumPy is unavailable, check the NumPy compatibility of the installed PyTorch wheel. The reference used the PyPI PyTorch build.
- For local-only model loading, set `MODEL` to your checkpoint and export `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.
- For DPO with LoRA on ms-swift 4.6.1, leave `REF_MODEL` unset. The trainer uses the adapter's base as its reference.

Use `python scripts/check_env.py` to report installed package versions, CUDA availability and visible devices before launching a job. [Training](../training/README.md) · [Environment checker](../scripts/README.md)
