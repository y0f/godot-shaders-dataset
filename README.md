# Godot Shaders dataset

Collects the shaders on [godotshaders.com](https://godotshaders.com) and compiles each one with Godot, so you know which still work.

The data is on Hugging Face: [y0f/godot-shaders](https://huggingface.co/datasets/y0f/godot-shaders). You only need this repository to collect it again.

## Usage

Needs Python 3.8 or newer, and [Godot](https://godotengine.org/download) 4.5 or newer for the second step.

```sh
python collect.py           # writes shaders.jsonl, takes over an hour the first time
python check.py <godot>     # adds the error column; <godot> is the path to the Godot executable
```

`collect.py` waits a second between pages and keeps them in `raw/`, so the next run only downloads what changed.

## License

The scripts are MIT. The shaders are not covered by that: each has its own license.

Not affiliated with Godot Shaders or the Godot project.
