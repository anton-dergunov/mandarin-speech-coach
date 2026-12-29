# Plan 13: Where the app runs

**Status:** Planned. **Depends on:** [09](09-pinyin-model.md). **Needs the owner:** a trial on the phone and the tablet, and the choice.

## Outcome

The app is used on the phone, installed like any other. It runs **on the device itself** if that works, otherwise with **the laptop as its server**. The page is the same in both cases: only what stands behind its `Coach` interface changes.

## Why this is open

The laptop was planned as the server because the first analysis took several seconds. Now it takes a tenth of a second. Measured on 28 December 2026 on a laptop with an M1 and the ready-made model:

| | |
| --- | --- |
| Loading | 6.3 s |
| First pass after loading | 1.1 s |
| Each later phrase of 2 to 3 seconds | 0.06 to 0.12 s |
| Memory on the GPU, all of it given back afterwards | 2.2 GB |

And our own model will be smaller:

| | Ready-made | [Plan 09](09-pinyin-model.md) |
| --- | --- | --- |
| Parameters | 315 million | about 95 million |
| Weights at 32 / 16 / 8 bit | 1.26 GB / 630 / 315 MB | about 380 / 190 / 95 MB |
| Outputs | 3,503 characters | initials, and finals with tones: a few hundred at most |

## The rule

**On the device,** if on the owner's iPhone, iPad and Android phone the model loads reliably, a phrase takes under two seconds, and the smaller weights lose nothing that shows in the numbers of the [test sets](../experiments/test-sets/README.md). **Else the laptop.** If only some of the devices manage it, the owner decides.

## Way A: on the device

A static page, for example on GitHub Pages, that loads the models once and keeps them.

- [ ] **Trial first,** before anything is ported: a page that only loads the model with ONNX Runtime Web and runs it on a stored recording. Loads? Seconds per phrase, the first and the tenth? Memory? Battery after 50 phrases? WebGPU, and WebAssembly without it.
  - The limit is the browser's, not the device's 12 GB. Developers report [about 2 GB for a page on an iPhone and more on an iPad](https://developer.apple.com/forums/thread/823061), and [ONNX models that fail on iOS 26](https://bugs.webkit.org/show_bug.cgi?id=311598). None of this is official, and it changes: look again.
- [ ] **Export** to ONNX at 16 and at 8 bit, and measure both with the [test sets](../experiments/test-sets/README.md).
- [ ] **Hosting.** A GitHub Pages site [may have 1 GB](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits), and git on GitHub refuses single files over 100 MB, so the weights may have to come from Hugging Face. Check whether WebAssembly gets several threads there: that needs headers which Pages, as far as we know, does not send.
- [ ] **Move the rest,** which is Python: alignment, tone rules with `pypinyin` and the word lists, comparison, pitch. SwiftF0 is an ONNX file already. Compare a port to TypeScript with running the library as Python in the browser. The stored results in `tests/data/analyses/` are the check for either.
- [ ] **Keep the models** on the device, show the download with its size, and say when a new version comes.

## Way B: the laptop as server

- [ ] **Reachable** only on `127.0.0.1`, and from the owner's devices through Tailscale, on a port of the laptop's own name:

  ```bash
  tailscale serve --bg --https=8447 http://127.0.0.1:8530
  tailscale serve --https=8447 off
  ```

  Never `reset`: other apps are served from there too. Turning on Tailscale's certificates makes the machine's name public in certificate logs.
- [ ] **Android** makes a real installed app only from the standard port; apps that differ only by port get in each other's way ([Acervo's notes](https://github.com/anton-dergunov/acervo-llm-dictionary/blob/main/docs/operations/deployment.md)). A name of its own would solve it, but then the laptop must be tagged, which replaces the owner's identity on it. The owner chose the port.
- [ ] **Closed to other websites:** accept only the hosts `localhost`, `127.0.0.1` and `*.ts.net`, and refuse requests that the browser marks as coming from another site. No access log, because phrases would be in it.
- [ ] **The model** is freed after 10 minutes without use, and loads when record is pressed, so that most of the seven seconds pass while one speaks. `POST /api/wake` exists already, for a model that is loaded but idle.
- [ ] **The laptop is asleep:** the page asks `/api/health` while it waits, says so, and keeps the recording to send again.
- [ ] **Start** by one command; starting at login is an option.

## Both ways

- [ ] **Installable:** manifest, icons made from `web/public/icon.svg`, and a service worker that stores the app, never the answers of the server.
- [ ] **Keep recordings,** with phrase and result, where the analysis runs; on the laptop in the ignored `data/recordings/`. A switch in the page, for each device, off at first (the owner's decision of 28 December 2026), so that another person's attempt does not change the owner's voice. Deleting one is one tap. Ids are checked against a pattern, because they become file names.
- [ ] **Remember the voice** from them. The stored results hold the pitch track, so `measure_voice` needs no sound again.
- [ ] **By hand, with a list:** Safari on iPhone and iPad, Chrome on Android; in the browser and installed. Safari's microphone in installed apps has broken before.

## Done when

The owner has practised ten phrases on the phone, and `docs/design.md` says where the app runs and why.
