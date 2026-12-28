import numpy as np
import pytest
from sounds import encode, silence, tone

from mandarin_speech_coach.audio import load, trim
from mandarin_speech_coach.errors import AudioError


@pytest.mark.parametrize(
    ("container", "codec", "rate", "channels"),
    [
        ("webm", "libopus", 48_000, 1),
        ("webm", "libopus", 48_000, 2),
        ("mp4", "aac", 48_000, 1),
        ("mp4", "aac", 44_100, 2),
        ("mp3", "libmp3lame", 44_100, 2),
        ("wav", "pcm_s16le", 24_000, 1),
        ("wav", "pcm_s16le", 48_000, 2),
    ],
)
def test_every_format_gives_the_same_sound_at_the_same_time(container, codec, rate, channels):
    samples = np.concatenate([silence(0.5, rate), tone(1.0, rate=rate), silence(0.5, rate)])

    recording = load(encode(samples, container, codec, rate, channels))

    assert recording.duration == pytest.approx(2.0, abs=0.06)
    assert recording.offset == pytest.approx(0.4, abs=0.03)
    assert recording.samples.size / 16_000 == pytest.approx(1.2, abs=0.05)
    middle = recording.samples[8_000:12_000]
    crossings = np.count_nonzero(np.diff(np.signbit(middle))) / 2
    assert crossings / 0.25 == pytest.approx(220, abs=4)
    assert np.abs(middle).max() == pytest.approx(0.3, abs=0.03)


def test_an_mp4_with_its_index_at_the_end_is_read_from_memory():
    data = encode(tone(1.0, rate=48_000), "mp4", "aac", 48_000)
    assert data.index(b"mdat") < data.index(b"moov")  # what a pipe cannot read

    assert load(data).duration == pytest.approx(1.0, abs=0.05)


def test_a_path_is_read(tmp_path):
    file = tmp_path / "one.wav"
    file.write_bytes(encode(tone(1.0), "wav", "pcm_s16le", 16_000))

    assert load(file).samples.size == load(str(file)).samples.size == 16_000


def test_quiet_speech_beside_a_loud_vowel_is_kept():
    quiet = tone(0.2, level=0.3 * 10 ** (-25 / 20))
    recording = trim(np.concatenate([silence(0.5), quiet, tone(0.5), silence(0.5)]))

    assert recording.offset == pytest.approx(0.4)


def test_silences_are_pauses_and_both_ends_but_not_closures():
    recording = trim(
        np.concatenate(
            [silence(1), tone(0.3), silence(0.08), tone(0.3), silence(0.4), tone(0.3), silence(1)]
        )
    )

    assert recording.offset == pytest.approx(0.9)
    assert np.array(recording.silences) == pytest.approx(
        np.array([(0, 0.1), (0.78, 1.18), (1.48, 1.58)]), abs=0.011
    )


def test_the_shortest_pause_can_be_chosen():
    recording = trim(np.concatenate([tone(0.3), silence(0.08), tone(0.3)]), min_pause=0.05)
    assert np.array(recording.silences) == pytest.approx(np.array([(0.3, 0.38)]), abs=0.011)


def test_a_recording_without_silence_is_left_alone():
    recording = trim(tone(0.503))

    assert (recording.offset, recording.samples.size) == (0, 8_048)
    assert recording.silences == ()


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"", "empty"),
        (encode(silence(0), "wav", "pcm_s16le", 16_000), "empty"),
        (encode(silence(1), "wav", "pcm_s16le", 16_000), "silent"),
        (encode(tone(1, level=0.0005), "wav", "pcm_s16le", 16_000), "silent"),
        (encode(tone(0.05), "wav", "pcm_s16le", 16_000), "too short"),
        (encode(tone(31), "wav", "pcm_s16le", 16_000), "longer than 30 seconds"),
        (b"this is no recording" * 100, "not a recording"),
        (b"#EXTM3U\n#EXTINF:1,\n/etc/hosts\n#EXT-X-ENDLIST\n", "not a recording"),
    ],
)
def test_an_unusable_recording_says_why(data, message):
    with pytest.raises(AudioError, match=message):
        load(data)


def test_a_missing_file_is_named(tmp_path):
    with pytest.raises(AudioError, match=r"nothing\.wav"):
        load(tmp_path / "nothing.wav")
