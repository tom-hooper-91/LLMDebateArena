"""LLM Debate Arena — Chat and Debate modes."""

from core import load_agents, stream_chat, warmup, get_color, ANSI_RESET, ANSI_DIM

BANNER = """\
==================================================
  LLM Debate Arena
  Type 'quit' or 'exit' to stop at any time
==================================================

[!] Reminder: Do not paste sensitive data.
    All outputs are AI-generated and untrusted.
"""


def pick_agent(agents: list[dict], prompt_text: str) -> dict:
    """Let the user pick an agent by number."""
    print(prompt_text)
    for i, agent in enumerate(agents, 1):
        print(f"  {i}. {get_color(agent)}{agent['name']}{ANSI_RESET}")
    while True:
        try:
            choice = input("  > ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(agents):
                return agents[idx]
        except (ValueError, EOFError, KeyboardInterrupt):
            pass
        print(f"  Please enter a number 1-{len(agents)}")


def chat_mode(agents: list[dict]) -> None:
    """Single-agent interactive chat."""
    agent = pick_agent(agents, "\nWhich agent would you like to chat with?")
    name = agent["name"]
    color = get_color(agent)

    print(f"\n  Chatting with {color}{name}{ANSI_RESET}\n")
    warmup(agent)

    while True:
        try:
            prompt = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if not prompt:
            continue
        if prompt.lower() in ("quit", "exit"):
            print("Goodbye!")
            break
        print(f"\n{color}{name}>{ANSI_RESET} ", end="")
        stream_chat(prompt, agent)
        print()


def debate_mode(agents: list[dict]) -> None:
    """1v1 debate with user steering between rounds."""
    first = pick_agent(agents, "\nWho should make the opening statement?")
    remaining = [a for a in agents if a["name"] != first["name"]]
    second = pick_agent(remaining, "\nWho should they debate against?")

    debaters = [first, second]
    colors = {a["name"]: get_color(a) for a in debaters}
    print(f"\n  Debate order: ", end="")
    print(" → ".join(f"{colors[a['name']]}{a['name']}{ANSI_RESET}" for a in debaters))
    print()

    # Warm up all debaters (skip duplicates on same port)
    warmed_ports = set()
    for agent in debaters:
        port = agent.get("port", 11434)
        if port not in warmed_ports:
            warmup(agent)
            warmed_ports.add(port)

    try:
        topic = input("Enter a debate topic:\n> ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
        return
    if not topic or topic.lower() in ("quit", "exit"):
        return

    print(f"\n{'=' * 50}")
    print(f"  DEBATE: {topic}")
    print(f"{'=' * 50}\n")

    round_num = 1
    responses = {}  # name -> last response

    while True:
        print(f"{ANSI_DIM}--- Round {round_num} ---{ANSI_RESET}\n")

        for i, agent in enumerate(debaters):
            name = agent["name"]
            color = colors[name]

            if round_num == 1 and i == 0:
                prompt = f"Debate topic: {topic}\n\nMake your opening argument."
            else:
                # Build context from other agents' most recent responses
                context_parts = []
                for other in debaters:
                    if other["name"] != name and other["name"] in responses:
                        context_parts.append(
                            f"{other['name']} argued:\n\"{responses[other['name']]}\""
                        )
                context = "\n\n".join(context_parts)
                action = "Make your opening argument." if round_num == 1 else "Make your rebuttal."
                prompt = f"Debate topic: {topic}\n\n{context}\n\n{action}"

            print(f"{color}{name}>{ANSI_RESET} ", end="")
            result = stream_chat(prompt, agent)
            print()

            if not result:
                print("[debate ended — no response from agent]")
                return

            responses[name] = result

        # --- Between rounds: user can steer ---
        print(f"{ANSI_DIM}{'-' * 50}{ANSI_RESET}")
        print("  Press Enter to continue, type to steer, or 'stop' to end")
        try:
            user_input = input("  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nDebate ended.")
            break

        if user_input.lower() in ("stop", "quit", "exit"):
            print("\nDebate ended.")
            break

        if user_input:
            topic = f"{topic}\n\nAdditional context from the moderator: {user_input}"

        round_num += 1


def main() -> None:
    """Entry point — mode selector."""
    print(BANNER)
    agents = load_agents()

    print("Select a mode:")
    print("  1. Chat  — talk to a single agent")
    print("  2. Debate — two agents debate a topic")
    while True:
        try:
            choice = input("  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return
        if choice == "1":
            chat_mode(agents)
            return
        elif choice == "2":
            debate_mode(agents)
            return
        print("  Please enter 1 or 2")


if __name__ == "__main__":
    main()
