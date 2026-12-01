# Benchmarks

**English** · [简体中文](README.zh-CN.md)

Pass the path to your JSONL file using `--benchmark` in the [evaluation guide](../../docs/EVAL.md).

Expected columns:

```json
{"sample_id": "sample_001", "image": "sample_001.jpg", "question": "...",
 "reference_answer": "...", "question_type": "blank", "bucket": "necessary", "oracle_region_0_1000": [100, 200, 400, 500]}
```

- `sample_id` is unique and is used to pair models in all comparisons;
- `question_type` is `mcq` or `blank`;
- `bucket` is optional and is used by `eval/summarize.py`;
- `image` is an absolute path or a path relative to the working directory. Pass `--image-root /path/to/images` to resolve relative image names at another location.

Recommended files:

| File | Content |
|---|---|
| `zoombench.jsonl` | ZoomBench (public) |
| `hrbench_4k.jsonl`, `hrbench_8k.jsonl` | HR-Bench splits |
| `aperture580_zh.eval.jsonl` | Aperture-580 evaluator input generated below |
| `zoombench_dev200.jsonl` | small split for smoke tests |

## Aperture-580

The Hugging Face release contains the bilingual annotations and preparation tools. A first image download requests **216.1 MB for all 580 images** directly from the Objects365-2020 test archives. Follow the Objects365 registration and usage terms. Run these commands from your datasets directory. [Image preparation guide](https://huggingface.co/datasets/Skywalker0410/Aperture-580#image-setup) · [Objects365 terms](https://www.objects365.org/download.html) · [Official BAAI dataset](https://data.baai.ac.cn/datadetail/Objects365_2020)

```bash
hf download Skywalker0410/Aperture-580 --repo-type dataset --local-dir Aperture-580
cd Aperture-580
python tools/fetch_images.py --list
python tools/fetch_images.py
```

`--list` works offline and shows each source archive, its image count and the expected download size. The next command reads only the required byte ranges directly from Objects365, verifies each image against its SHA-256 and places it in `images/`. Rerun the command to reuse verified images.

If you already have original `.tar.gz` packages or extracted images, point the local preparation tool to the files or their directory. For manual downloads, `test/images/v2/patch40.tar.gz` alone contains 551 of the 580 benchmark images verified by SHA-256. Downloading all 21 required archives in full takes **16.44 GB**. [Source index](https://huggingface.co/datasets/Skywalker0410/Aperture-580/blob/main/data/objects365_sources.json)

| Official directory | Package numbers (`N` in `patchN.tar.gz`) | Images |
| --- | --- | ---: |
| `test/images/v1/` | 1, 3, 6, 8, 10, 12 | 11 |
| `test/images/v2/` | 17, 21, 23, 25, 26, 27, 29, 31, 35, 36, 40, 42, 44, 48, 49 | 569 |

```bash
python tools/prepare_images.py --source "/path/to/Objects365/test/images"
```

Once it reports `580/580 matched`, generate the evaluator input in the same directory. The paper uses the Chinese questions. For English, use `--lang en` and a corresponding output filename.

```bash
python tools/make_eval_jsonl.py --lang zh --out aperture580_zh.eval.jsonl
```

Pass the generated JSONL path to the ZoomLynx evaluator with `--benchmark`. Its image paths point to the prepared files on your machine.
