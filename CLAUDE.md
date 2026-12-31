# Rules for changes

- Every change to the app gets a new version in `app/VERSION` and, at the top of `CHANGELOG.md`, a section
  `## <version> (<date>)` with a short summary of the new features and corrections, in English and from the users' point of view.
- Documentation on GitHub is written in English. The interface is written in German in the code; add the English version of every new text to
  `app/static/js/lang-en.js` (checked by `tests/test_lang.py`).
- The workflow writes `sbom/spotter-arc.spdx.json` and the image tags in the chart after every build. Do not change them by hand.
- Change Python dependencies in `app/requirements.in` and regenerate `app/requirements.txt` from it (the command is written there).
- The repository and the image are public: no real names, internal host names or credentials.
