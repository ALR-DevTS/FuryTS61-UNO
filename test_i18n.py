"""Test localization and stable internal identifiers without a graphical display."""
import json
import os
import string
import tempfile
from pathlib import Path
from unittest.mock import patch
import i18n
import furyrgb as f

def formats(text):
    return {key for _, key, _, _ in string.Formatter().parse(text) if key is not None}

def main():
    keys = set(i18n.TRANSLATIONS["en"])
    assert keys == set(i18n.TRANSLATIONS["pt_BR"])
    for name in list(f.STYLES) + list(f.THEMES) + list(f.Studio.PAGES) + list(f.CATEGORIES) + list(f.AUDIO_PALETTES) + list(f.GRADIENTS) + list(f.GAME_STYLES) + list(f.SOURCES):
        assert name in keys, name
    for lang, entries in i18n.TRANSLATIONS.items():
        for source, dest in entries.items():
            assert formats(source) == formats(dest), (lang, source)
    for lang in i18n.LANGUAGES:
        i18n.set_language(lang)
        assert len(set(i18n.tr(s) for s in f.STYLES)) == 86
        assert len(set(i18n.tr(s) for s in f.THEMES)) == 11
        assert "12" in i18n.tr("Probando índice {n}…", n=12)
        assert i18n.tr_error("Modo personalizado rechazado: ff ff").endswith("ff ff")
        sample = f.audio_palette((.2,.3,.6),"Espectro",f.AUDIO_DEFAULTS,now=.5)
        if lang == "en": reference = sample
        else: assert sample == reference
    with tempfile.TemporaryDirectory() as d:
        config = Path(d) / "profile.json"
        for locale, expected in [("es_MX.UTF-8","es"),("pt_BR.UTF-8","pt_BR"),("en_US.UTF-8","en"),("ja_JP.UTF-8","en")]:
            with patch.dict(os.environ, {"LC_ALL":locale}):
                assert i18n.saved_language(config) == expected
        for code in i18n.LANGUAGES:
            config.write_text(json.dumps({"language":code}))
            assert i18n.saved_language(config) == code
        config.write_text('{"language":{}}')
        with patch.dict(os.environ, {"LC_ALL":"C"}):
            assert i18n.saved_language(config) == "en"
    i18n.set_language("en")
    assert i18n.tr("Iluminación") == "Lighting"
    i18n.set_language("pt_BR")
    assert i18n.tr("Iluminación") == "Iluminação"
    print("PASS: 3 languages, effect/theme coverage, placeholders, locale detection, persistence and canonical LED output.")

if __name__ == "__main__":
    main()
