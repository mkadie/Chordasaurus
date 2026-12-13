"""Speech-only respellings (aac/app/speech.py SPEAK_AS): the voice gets the respelling, nothing else changes.
T-Rex 2026-12-03: the device said "cool" for "school" (Piper lessac drops a word-initial /s/ before /k/)."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "aac" / "app"))
import speech  # noqa: E402


def test_school_is_respelled_for_the_voice_in_any_case_and_inside_a_line():
    assert speech.respell("school") == speech.SPEAK_AS["school"]
    assert speech.respell("School") == speech.SPEAK_AS["school"]
    assert speech.respell("go to school today") == f"go to {speech.SPEAK_AS['school']} today"
    assert speech.respell("schools") == speech.SPEAK_AS["schools"]


def test_other_words_and_parts_of_words_are_untouched():
    for t in ("schoolwork", "preschool", "cool", "scholar", "people friends", "", "it's school's"):
        assert speech.respell(t) == t              # whole words only; "school's" is its own token


def test_the_cache_key_follows_the_respelling_so_the_bad_file_is_never_reused(tmp_path):
    sp = speech.Speech(cache_root=tmp_path)
    assert sp.key("school") == sp.key("School") == sp.key(speech.SPEAK_AS["school"])
    assert sp.key("school") != sp.key("cool")
    bad = sp.cache / (__import__("hashlib").sha1(f"{sp.voice}|{sp.length_scale}|school".encode()).hexdigest() + ".wav")
    bad.write_bytes(b"RIFF old")                   # the 2026-10-31 file under the OLD key
    assert sp.cached("school") is None             # not reused: the next say synthesizes the respelling


def test_s_cluster_fixes_move_the_stress_after_the_s():
    """Initial s + p loses its /s/ in lessac (RESULTS 2026-12-03); T-Rex: "apply the s-cluster fix to sport and spring"."""
    assert speech.respell("Sport") == "[[ sˈpoːɹt ]]"
    assert speech.respell("sports") == "[[ sˈpoːɹts ]]"
    assert speech.respell("spring break") == "[[ sˈpɹɪŋ ]] break"
    for word in ("school", "schools", "sport", "sports", "spring"):
        assert speech.SPEAK_AS[word].startswith("[[ sˈ")      # the stress mark sits right after the s
