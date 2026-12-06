#!/usr/bin/env python3
import json
import os
import subprocess
import sys

try:
    from groq import Groq
except ImportError:
    Groq = None


class C:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"
    GREY = "\033[90m"


class Tool:
    def __init__(self, name, description, folder, run_cmd):
        self.name = name
        self.description = description
        self.folder = folder
        self.run_cmd = run_cmd

    def run(self, extra_args=""):
        cmd = self.run_cmd
        if extra_args:
            cmd += " " + extra_args
        print(f"\n{C.GREEN}[+] Running: {cmd}{C.RESET}\n")
        subprocess.run(cmd, shell=True)


class ToolLibrary:
    def __init__(self, json_path="tools.json"):
        self.tools = []
        self.load(json_path)

    def load(self, json_path):
        if not os.path.exists(json_path):
            print(f"[!] {json_path} not found.")
            sys.exit(1)
        with open(json_path, "r") as f:
            data = json.load(f)
        for t in data.get("tools", []):
            self.tools.append(Tool(t["name"], t["description"], t["folder"], t["run_cmd"]))

    def list_tools(self):
        for i, tool in enumerate(self.tools, 1):
            print(f"  {C.YELLOW}[{i:2}]{C.RESET} {C.BOLD}{C.CYAN}{tool.name}{C.RESET}")
            print(f"       {C.GREY}{tool.description}{C.RESET}")

    def get_by_index(self, idx):
        if 1 <= idx <= len(self.tools):
            return self.tools[idx - 1]
        return None

    def get_by_name(self, name):
        for tool in self.tools:
            if tool.name.lower() == name.lower():
                return tool
        return None

    def descriptions_blob(self):
        return "\n".join(f"{t.name}: {t.description}" for t in self.tools)


class GroqAdvisor:
    def __init__(self, library, api_key=None):
        self.library = library
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        self.client = Groq(api_key=self.api_key) if (Groq and self.api_key) else None

    def available(self):
        return self.client is not None

    def suggest(self, goal_text):
        if not self.available():
            print("[!] Groq not configured. Set GROQ_API_KEY env var.")
            return None

        prompt = (
            "You are a tool picker for a red team toolkit. "
            "Given the user's goal, pick exactly ONE tool name from the list below "
            "that best fits. Reply with ONLY the exact tool name, nothing else.\n\n"
            f"Tools:\n{self.library.descriptions_blob()}\n\n"
            f"User goal: {goal_text}\n\n"
            "Best tool name:"
        )

        resp = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        answer = resp.choices[0].message.content.strip()
        return self.library.get_by_name(answer)


class MenuApp:
    BANNER = r"""
  ____          _   _____           _ _
 |  _ \ ___  __| | |_   _|__   ___ | | |__   _____  __
 | |_) / _ \/ _` |   | |/ _ \ / _ \| | '_ \ / _ \ \/ /
 |  _ <  __/ (_| |   | | (_) | (_) | | |_) | (_) >  <
 |_| \_\___|\__,_|   |_|\___/ \___/|_|_.__/ \___/_/\_\

        AI-Automated-Red-Team-Tools  --  Launcher
"""

    def __init__(self):
        self.library = ToolLibrary("tools.json")
        self.advisor = GroqAdvisor(self.library)

    def print_banner(self):
        print(f"{C.MAGENTA}{C.BOLD}{self.BANNER}{C.RESET}")

    def print_main_menu(self):
        print(f"{C.BOLD}Choose an option:{C.RESET}")
        print(f"  {C.YELLOW}[N]{C.RESET} Run tool by number")
        print(f"  {C.YELLOW}[A]{C.RESET} Ask AI which tool fits my goal")
        print(f"  {C.YELLOW}[Q]{C.RESET} Quit")

    def run_tool_flow(self):
        choice = input(f"\n{C.CYAN}Enter tool number to run:{C.RESET} ").strip()
        if not choice.isdigit():
            print(f"{C.RED}[!] Invalid input.{C.RESET}")
            return
        tool = self.library.get_by_index(int(choice))
        if not tool:
            print(f"{C.RED}[!] No such tool.{C.RESET}")
            return
        args = input(f"{C.CYAN}Args for {tool.name} (blank for none):{C.RESET} ").strip()
        tool.run(args)

    def ask_ai_flow(self):
        if not self.advisor.available():
            print(f"{C.RED}[!] Set GROQ_API_KEY env var first.{C.RESET}")
            return
        goal = input(f"{C.CYAN}Describe what you're trying to do:{C.RESET} ").strip()
        print(f"\n{C.GREY}[*] Asking Groq...{C.RESET}\n")
        tool = self.advisor.suggest(goal)
        if not tool:
            print(f"{C.RED}[!] Could not match a tool.{C.RESET}")
            return
        print(f"{C.GREEN}[+] Suggested tool: {C.BOLD}{tool.name}{C.RESET}")
        print(f"    {C.GREY}{tool.description}{C.RESET}")
        run_now = input(f"{C.CYAN}Run it now? (y/n):{C.RESET} ").strip().lower()
        if run_now == "y":
            args = input(f"{C.CYAN}Args for {tool.name} (blank for none):{C.RESET} ").strip()
            tool.run(args)

    def loop(self):
        self.print_banner()
        self.library.list_tools()
        while True:
            print()
            self.print_main_menu()
            choice = input(f"\n{C.MAGENTA}>{C.RESET} ").strip().lower()
            if choice == "n":
                self.run_tool_flow()
            elif choice == "a":
                self.ask_ai_flow()
            elif choice == "q":
                print(f"{C.GREY}Bye.{C.RESET}")
                break
            else:
                print(f"{C.RED}[!] Invalid choice.{C.RESET}")
            print()


if __name__ == "__main__":
    MenuApp().loop()