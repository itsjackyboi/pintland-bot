"""Slot new human rumors into rumors.txt ahead of the AI filler.

Usage: python add_rumors.py new_rumors.json --last-row N

new_rumors.json is a JSON list of rumor texts, oldest first. N is the last
sheet row they came from. Rumor N airs on day N, counting from EPOCH, so
rumors go in at tomorrow's number or later and everything after them moves
down. Nothing that has aired, or airs today, is ever moved.
"""
import argparse
import json
import re

from pintland_calendar import EPOCH, get_today, load_rumors, pick_rumor

HEADER = "TAVERN RUMORS OF THE PINTLAND ISLES\nGossip, Misinformation & Chatter"
STATE_FILE = "rumor-sync-state.json"
MAX_LENGTH = 1500  # Discord rejects messages over 2000 characters


def clean(text):
    text = text.replace("\r\n", "\n").strip()
    # A line starting "12. " would be read as the start of another rumor.
    return re.sub(r"\n(?=\d+\.\s)", " ", text)


def insert_rumors(rumors, new, next_insert_line, tomorrow):
    """Return (updated rumors, number of the first inserted rumor)."""
    rumors = list(rumors)
    start = max(next_insert_line, tomorrow)
    # If the filler has run out, write in the reruns up to the insert point.
    while len(rumors) < start - 1:
        rumors.append(pick_rumor(rumors, len(rumors) + 1))
    rumors[start - 1:start - 1] = new
    return rumors, start


def write_rumors(rumors):
    body = "\n\n".join(f"{i}. {text}" for i, text in enumerate(rumors, 1))
    with open("rumors.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{HEADER}\n\n{body}\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("new_rumors")
    parser.add_argument("--last-row", type=int, required=True)
    args = parser.parse_args()

    with open(args.new_rumors, encoding="utf-8") as f:
        new = [clean(text) for text in json.load(f)]
    with open(STATE_FILE, encoding="utf-8") as f:
        state = json.load(f)

    if not new or not all(new):
        raise SystemExit("Nothing changed: the rumor list is empty or has a blank entry.")
    too_long = [text[:60] for text in new if len(text) > MAX_LENGTH]
    if too_long:
        raise SystemExit(f"Nothing changed: over {MAX_LENGTH} characters: {too_long}")
    if args.last_row <= state["last_processed_row"]:
        raise SystemExit("Nothing changed: those sheet rows were already processed.")

    tomorrow = (get_today() - EPOCH).days + 2
    rumors, start = insert_rumors(load_rumors(), new, state["next_insert_line"], tomorrow)
    write_rumors(rumors)

    state["next_insert_line"] = start + len(new)
    state["last_processed_row"] = args.last_row
    with open(STATE_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, indent=2)
        f.write("\n")

    print(f"Inserted {len(new)} human rumors at {start}-{start + len(new) - 1}.")
    print(f"next_insert_line={state['next_insert_line']} last_processed_row={args.last_row}")
    print(f"Unaired rumors left: {len(rumors) - tomorrow + 1}")


if __name__ == "__main__":
    main()
