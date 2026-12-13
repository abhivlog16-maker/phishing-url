
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from detector import IP_DFA, KEYWORD_DFA, KEYWORD_NFA, classify


def show(result, trace=False):
    print(f"[{result.label.upper():10}] {result.url}")
    for r in result.reasons:
        print(f"      - {r}")
    if trace and result.label != "invalid":
        moves = KEYWORD_DFA.trace(result.url.strip().lower())
        shown = [f"{a} -{c}-> {b}" for a, c, b in moves if not (a == b == "q0")]
        print("      keyword DFA path:", "; ".join(shown[:12]) or "stays in q0")


def main():
    ap = argparse.ArgumentParser(description="Phishing URL detector (DFA/NFA/CFG)")
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--file", help="text file with one URL per line")
    ap.add_argument("--trace", action="store_true", help="show keyword-DFA moves")
    ap.add_argument("--table", action="store_true", help="print automata tables")
    args = ap.parse_args()

    if args.table:
        print("Keyword DFA (-> start, * accepting)\n")
        print(KEYWORD_DFA.table())
        print("\nKeyword NFA converted by subset construction:", len(KEYWORD_NFA.to_dfa().states),
              "DFA states (vs", len(KEYWORD_DFA.states), "in the hand-built DFA)")
        print("\nIP-address DFA\n")
        print(IP_DFA.table())
        return

    urls = list(args.urls)
    if args.file:
        with open(args.file) as f:
            urls += [line.strip() for line in f if line.strip()]
    if urls:
        for u in urls:
            show(classify(u), args.trace)
        return

    print("Enter a URL (blank line to quit).")
    while True:
        u = input("url> ").strip()
        if not u:
            break
        show(classify(u), args.trace)


if __name__ == "__main__":
    main()