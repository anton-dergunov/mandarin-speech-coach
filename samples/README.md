# Sample recordings

Ten recordings for trying the command and for the slow tests. **No person was recorded:** the voices are synthetic.

| File | Phrase | Voice |
| --- | --- | --- |
| `machine-learning.wav` | 我喜欢机器学习 | `zf_xiaoxiao` |
| `thanks.wav` | 谢谢 | `zm_yunxi` |
| `exhibition-hall.wav` | 展览馆 | `zf_xiaoxiao` |
| `fine-thanks.wav` | 你好，我很好 | `zm_yunxi` |
| `weather.wav` | 今天天气很好 | `zf_xiaoxiao` |
| `teacher.wav` | 他不是老师 | `zm_yunxi` |
| `cinema.wav` | 明天我想跟老师一起去北京看电影 | `zm_yunxi` |
| `weather-two-mistakes.wav` | 今天天气很好, said as 今天天**骑**很**号** | `zf_xiaoxiao` |
| `weather-one-mistake.wav` | 今天天气很好, said as 今天天气很**号** | `zf_xiaoxiao` |
| `weather-wrong-sound.wav` | 今天天气很好, said as 今天天**记**很好 | `zf_xiaoxiao` |

- **Origin:** made on 28 December 2026 with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) v1.0 (Apache 2.0), package `kokoro` 0.9.4, by [`make_samples.py`](make_samples.py).
- **Three hold mistakes on purpose:** the synthesizer got other characters, with a wrong tone or a wrong consonant.
- **`times.json`** says when each syllable was spoken. The synthesizer decides how long every sound lasts, so these times do not depend on any aligner. They are exact to about 25 ms, its unit of time. The last syllable includes the silence after it.
- They are good test material, not a model for a learner's ear. The [reference voices](../experiments/reference-voice/README.md) are others.

To make them again, run `uv run make_samples.py` in this folder.
