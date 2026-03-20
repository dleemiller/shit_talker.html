#!/usr/bin/env python3
"""
generate_phonemes.py — Offline script to generate pre-computed phoneme IDs for all phrases.

Usage:
    python tools/generate_phonemes.py <model_config.onnx.json> [--output phonemes.json]

This reads the phoneme_id_map from a Piper model config and generates phoneme IDs
for every built-in phrase in Shit Talker. The output JSON can be pasted into
index.html's PRECOMPUTED_PHONEMES constant.

For best quality, install piper_phonemize:
    pip install piper-phonemize

If piper_phonemize is not available, falls back to character-level mapping.
"""

import argparse
import json
import sys
from pathlib import Path

# All built-in phrases from the app
PHRASES = [
    # Questions
    "Who?", "Where?", "When?", "Well?", "What?", "Why?", "How?", "Now?",
    # Statements
    "Yes", "No", "I don't know", "Hello", "OK", "I think so", "Goodbye",
    "Maybe", "Please", "Thank you", "You're welcome", "Sorry",
    # Insults
    "Fuck you!", "Shut up!", "Asshole!", "Go to hell!", "Monkey face!",
    "You suck!", "Eat shit!", "Dumbass!", "Jackass!", "Loser!",
    # Long phrases
    "What the hell do you want?",
    "I'm going to kick your ass!",
    "You're an idiot!",
    "What are you looking at?",
    "I don't give a damn!",
    "Who the hell is this?",
    "Get off my property!",
    "Kiss my ass!",
    "You make me sick!",
    "What's your problem?",
    "That's what she said",
    "Are you stupid or something?",
    "I'm calling the cops!",
    "Your mother was a hamster!",
    "I fart in your general direction!",
    "Do you know who I am?",
    "You smell like a wet dog!",
    "Go play in traffic!",
    "I've seen smarter sandwiches",
    "You fight like a dairy farmer",
    "Is that your face or did your neck throw up?",
    "Hey! Listen to me!",
    "Leave me alone!",
    "I want to speak to your manager!",
    "This is a prank call",
    "I'm not wearing any pants",
    "My dog is smarter than you",
    "You're not my real dad!",
    "I didn't do it, nobody saw me",
    "That's the dumbest thing I've ever heard",
    "Do you kiss your mother with that mouth?",
    "I know you are but what am I?",
    "I'm rubber and you're glue",
    "Takes one to know one",
    "Yo mama is so fat",
    "Hold on a second",
    "Can you repeat that?",
    "I can't hear you",
    "Speak up, moron!",
    "That's what I thought",
    "What did you just say to me?",
    "You'll be hearing from my lawyer!",
    # Extra insults from the Random Insult bank
    "You're so ugly, when you were born the doctor slapped your mother",
    "If brains were dynamite, you wouldn't have enough to blow your nose",
    "You're about as useful as a screen door on a submarine",
    "I'd agree with you but then we'd both be wrong",
    "You're the reason they put instructions on shampoo bottles",
]


def char_map_phonemize(text: str, phoneme_id_map: dict) -> list[int]:
    """Simple character-level phonemization using phoneme_id_map."""
    ids = []

    # BOS
    if "^" in phoneme_id_map:
        ids.extend(phoneme_id_map["^"])

    lower = text.lower()
    for ch in lower:
        if ch in phoneme_id_map:
            ids.extend(phoneme_id_map[ch])
        elif ch == " " and " " in phoneme_id_map:
            ids.extend(phoneme_id_map[" "])
        # PAD between each
        if "_" in phoneme_id_map:
            ids.extend(phoneme_id_map["_"])

    # EOS
    if "$" in phoneme_id_map:
        ids.extend(phoneme_id_map["$"])

    return ids


def espeak_phonemize(text: str, phoneme_id_map: dict, language: str = "en-us") -> list[int]:
    """
    Use piper_phonemize (espeak-ng wrapper) for proper phonemization.
    Falls back to char_map if not available.
    """
    try:
        from piper_phonemize import phonemize_espeak
    except ImportError:
        print(f"  [warn] piper_phonemize not installed, using char fallback for: {text[:40]}",
              file=sys.stderr)
        return char_map_phonemize(text, phoneme_id_map)

    # Get IPA phonemes from espeak
    phoneme_strs = phonemize_espeak(text, language)

    # Convert phoneme string to IDs using the map
    ids = []

    # BOS
    if "^" in phoneme_id_map:
        ids.extend(phoneme_id_map["^"])

    for sentence_phonemes in phoneme_strs:
        for phoneme in sentence_phonemes:
            if phoneme in phoneme_id_map:
                ids.extend(phoneme_id_map[phoneme])
            # PAD after each phoneme
            if "_" in phoneme_id_map:
                ids.extend(phoneme_id_map["_"])

    # EOS
    if "$" in phoneme_id_map:
        ids.extend(phoneme_id_map["$"])

    return ids


def main():
    parser = argparse.ArgumentParser(description="Generate pre-computed phoneme IDs for Shit Talker phrases")
    parser.add_argument("config", help="Path to Piper .onnx.json config file")
    parser.add_argument("--output", "-o", default="phonemes.json",
                        help="Output JSON file (default: phonemes.json)")
    parser.add_argument("--method", choices=["espeak", "charmap"], default="espeak",
                        help="Phonemization method (default: espeak)")
    parser.add_argument("--language", default="en-us",
                        help="Language for espeak phonemization (default: en-us)")
    args = parser.parse_args()

    # Load config
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: Config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    with open(config_path) as f:
        config = json.load(f)

    phoneme_id_map = config.get("phoneme_id_map")
    if not phoneme_id_map:
        print("Error: No phoneme_id_map found in config", file=sys.stderr)
        sys.exit(1)

    print(f"Loaded phoneme_id_map with {len(phoneme_id_map)} entries")

    # Generate phoneme IDs for each phrase
    result = {}
    method = espeak_phonemize if args.method == "espeak" else char_map_phonemize

    for phrase in PHRASES:
        if args.method == "espeak":
            ids = espeak_phonemize(phrase, phoneme_id_map, args.language)
        else:
            ids = char_map_phonemize(phrase, phoneme_id_map)

        result[phrase] = ids
        print(f"  {phrase[:50]:50s} -> {len(ids)} IDs")

    # Write output
    output_path = Path(args.output)
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"\nWrote {len(result)} phrases to {output_path}")
    print(f"\nTo use in index.html, paste this into PRECOMPUTED_PHONEMES:")
    print(f"  const PRECOMPUTED_PHONEMES = {json.dumps(result)};")
    print(f"\n(or load it via a <script> tag)")


if __name__ == "__main__":
    main()
