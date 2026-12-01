# H800 环境说明

[English](H800_NOTES.md) · **简体中文**

H800 参考环境使用 PyTorch 2.8.0、torchvision 0.23.0、transformers 5.5.4 和 ms-swift 4.6.1。原版本记录了单张 H800 运行 SFT 和八张 H800 运行 DPO 的成功记录。八卡 SFT 的数据预处理阶段曾出现子进程偶发退出。[H800 依赖文件](../requirements-h800.txt)

- ms-swift 4.6.1 的参考环境使用 datasets 4.8.4 和 pyarrow 21.0.0。Qwen3-VL 训练还会导入 qwen-vl-utils 和 msgspec。
- 如果 PyTorch 提示 NumPy 不可用，请核对当前 PyTorch 安装包与 NumPy 的兼容性。参考环境使用 PyPI 的 PyTorch 构建。
- 仅从本地加载模型时，将 `MODEL` 指向检查点目录，并导出 `HF_HUB_OFFLINE=1` 和 `TRANSFORMERS_OFFLINE=1`。
- 在 ms-swift 4.6.1 上使用 LoRA 运行 DPO 时，将 `REF_MODEL` 留空。训练器以适配器的基座模型作为参考策略。

启动任务前，运行 `python scripts/check_env.py` 查看已安装的软件包版本、CUDA 可用性和可见设备。[训练指南](../training/README.zh-CN.md) · [环境检查](../scripts/README.zh-CN.md)
