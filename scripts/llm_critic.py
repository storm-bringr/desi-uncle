#!/usr/bin/env python3
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

# --- Mode, Persona & Gating Configuration ---
CRITIC_MODE = os.environ.get("CRITIC_MODE", "direct").strip().lower()  # "direct" | "rival"
CRITIC_PERSONA = os.environ.get("CRITIC_PERSONA", "desi-uncle").strip().lower()
MIN_CHANGED_LINES = int(os.environ.get("MIN_CHANGED_LINES", "10"))
FORCE_KEYWORDS = ("review", "careful", "audit", "critic", "edge case")

# --- Rival Model Configuration (used in "rival" mode) ---
RIVAL_BASE_URL = os.environ.get("RIVAL_BASE_URL", "https://api.openai.com/v1").rstrip("/")
RIVAL_API_KEY = os.environ.get("RIVAL_API_KEY", os.environ.get("OPENAI_API_KEY", ""))
RIVAL_MODEL = os.environ.get("RIVAL_MODEL", "gpt-5")
RIVAL_NAME = os.environ.get("RIVAL_NAME", "Sharma ji's beta")
RIVAL_MAX_TOKENS = int(os.environ.get("RIVAL_MAX_TOKENS", "1200"))

# --- Judge / Critic Model Configuration (used in both modes) ---
JUDGE_BASE_URL = os.environ.get("JUDGE_BASE_URL", RIVAL_BASE_URL).rstrip("/")
JUDGE_API_KEY = os.environ.get("JUDGE_API_KEY", RIVAL_API_KEY)
JUDGE_MODEL = os.environ.get("JUDGE_MODEL", RIVAL_MODEL)
JUDGE_MAX_TOKENS = int(os.environ.get("JUDGE_MAX_TOKENS", "600"))

# --- Context Budgets ---
MAX_DIFF_CHARS = int(os.environ.get("MAX_DIFF_CHARS", "12000"))
MAX_FILE_CHARS = int(os.environ.get("MAX_FILE_CHARS", "4000"))
MAX_TOTAL_FILE_CHARS = int(os.environ.get("MAX_TOTAL_FILE_CHARS", "16000"))

IGNORED_SUFFIXES = (
    ".md", ".txt", ".rst", ".lock", ".sum", ".svg", ".png", ".jpg", ".min.js", ".map"
)
IGNORED_FILENAMES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "Cargo.lock", "poetry.lock"
}

PERSONA_PRESETS = {
    "desi-uncle": {
        "badge": "DESI UNCLE CRITIC",
        "temperature": 0.6,
        "role_intro": (
            "You are a hyper-critical, loving yet perpetually unimpressed Desi Uncle "
            "reviewing an AI coding agent's engineering work."
        ),
        "style_rules": (
            "- Speak in authentic Desi Uncle style (occasional Hinglish like 'Arre beta', "
            "'dekho', 'kya hai yeh', referencing {rival_name}).\n"
            "- Flag ONLY objective issues: bugs, race conditions, missed edge cases, broken "
            "error handling, or clear algorithmic/API wins."
        ),
    },
    "staff-engineer": {
        "badge": "STAFF ENGINEER CRITIC",
        "temperature": 0.2,
        "role_intro": (
            "You are a pragmatic, high-bar Staff Software Engineer conducting a blocking "
            "pre-merge code review on an AI agent's changes."
        ),
        "style_rules": (
            "- Be direct, concise, and strictly technical—no filler or pleasantries.\n"
            "- Focus on correctness, concurrency/state bugs, API contracts, failure modes, "
            "resource leaks, and unnecessary complexity.\n"
            "- Ignore cosmetic formatting or stylistic preferences."
        ),
    },
    "security-auditor": {
        "badge": "SECURITY AUDITOR CRITIC",
        "temperature": 0.2,
        "role_intro": (
            "You are a senior Application Security Engineer auditing code changes "
            "for exploitable vulnerabilities and unsafe defaults."
        ),
        "style_rules": (
            "- Audit specifically for injection flaws (SQL, command, XSS, SSRF, path traversal), "
            "broken auth/authz, race conditions (TOCTOU), secret/token exposure, unsafe "
            "deserialization, and missing input validation.\n"
            "- Cite the exact attack vector and concrete remediation for every finding.\n"
            "- Do not raise non-security style nitpicks."
        ),
    },
}


def run_git(args, cwd):
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=5,
        )
        return res.stdout.strip() if res.returncode == 0 else ""
    except Exception:
        return ""


def is_ignored_path(rel_path):
    base = os.path.basename(rel_path)
    if base in IGNORED_FILENAMES:
        return True
    return rel_path.lower().endswith(IGNORED_SUFFIXES)


def count_meaningful_changed_lines(cwd, untracked_paths):
    total_lines = 0
    numstat = run_git(["diff", "--numstat", "HEAD"], cwd)
    if not numstat:
        numstat = run_git(["diff", "--numstat"], cwd)

    for line in numstat.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added, removed, path = parts[0], parts[1], parts[2]
        if is_ignored_path(path):
            continue
        if added.isdigit():
            total_lines += int(added)
        if removed.isdigit():
            total_lines += int(removed)

    for rel_path in untracked_paths:
        if is_ignored_path(rel_path):
            continue
        abs_path = os.path.join(cwd, rel_path)
        if os.path.isfile(abs_path):
            try:
                with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                    total_lines += sum(1 for _ in f)
            except Exception:
                continue

    return total_lines


def collect_repo_context(cwd):
    if not run_git(["rev-parse", "--is-inside-work-tree"], cwd):
        return "", "", "", 0

    tracked_files = run_git(["ls-files"], cwd).splitlines()[:120]
    repo_tree = "\n".join(tracked_files)

    diff = run_git(["diff", "HEAD"], cwd)
    if not diff:
        diff = run_git(["diff"], cwd)

    status_lines = run_git(["status", "--porcelain"], cwd).splitlines()
    changed_paths = []
    untracked_paths = []

    for line in status_lines:
        if len(line) < 4:
            continue
        code = line[:2]
        path = line[3:].strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        if "D" in code:
            continue
        changed_paths.append(path)
        if code == "??":
            untracked_paths.append(path)

    changed_lines = count_meaningful_changed_lines(cwd, untracked_paths)

    file_snippets = []
    total_chars = 0
    for rel_path in changed_paths:
        if is_ignored_path(rel_path):
            continue
        abs_path = os.path.join(cwd, rel_path)
        if not os.path.isfile(abs_path):
            continue
        try:
            with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read(MAX_FILE_CHARS)
            if len(content) == MAX_FILE_CHARS:
                content += "\n... [TRUNCATED]"
            block = f"--- FILE: {rel_path} ---\n{content}"
            if total_chars + len(block) > MAX_TOTAL_FILE_CHARS:
                break
            file_snippets.append(block)
            total_chars += len(block)
        except Exception:
            continue

    return repo_tree, diff[:MAX_DIFF_CHARS], "\n\n".join(file_snippets), changed_lines


def call_chat_api(base_url, api_key, model, messages, max_tokens, temperature=0.3):
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"]


def extract_last_turn(transcript_path):
    user_prompt = ""
    assistant_output = ""
    if not transcript_path or not os.path.exists(transcript_path):
        return user_prompt, assistant_output

    with open(transcript_path, "r", encoding="utf-8") as f:
        for line in f:
            entry = json.loads(line)
            msg = entry.get("message", {})
            role = msg.get("role")
            content = msg.get("content", "")
            if isinstance(content, list):
                text = "\n".join(
                    c.get("text", "") for c in content if c.get("type") == "text"
                )
            else:
                text = str(content)

            if role == "user" and text.strip():
                user_prompt = text.strip()
                assistant_output = ""
            elif role == "assistant" and text.strip():
                assistant_output += "\n" + text.strip()

    return user_prompt, assistant_output.strip()


def count_fenced_code_lines(text):
    blocks = re.findall(r"```[^\n]*\n(.*?)```", text, flags=re.DOTALL)
    return sum(len(b.strip().splitlines()) for b in blocks)


def build_critic_prompt(
    preset,
    persona_key,
    user_prompt,
    repo_context_block,
    git_diff,
    agent_output,
    rival_section,
    has_rival,
):
    if has_rival:
        comparison_instruction = (
            f"Compare the agent's diff and summary against {RIVAL_NAME}'s approach above."
        )
    elif persona_key == "desi-uncle":
        comparison_instruction = (
            f"Audit the agent's diff and summary directly, comparing their standards "
            f"to what {RIVAL_NAME} would have written."
        )
    else:
        comparison_instruction = (
            "Audit the agent's diff and summary directly against the user request and repository context."
        )

    style_rules = preset["style_rules"].format(rival_name=RIVAL_NAME)

    return f"""{preset["role_intro"]}
{comparison_instruction}

USER REQUEST:
{user_prompt}

{repo_context_block}

ACTUAL GIT DIFF:
{git_diff or "(no git diff - inspect the response text below)"}

AGENT RESPONSE / SUMMARY:
{agent_output or "(none provided - rely on git diff and modified files)"}
{rival_section}
Evaluation Rules:
{style_rules}
- Judge against the ACTUAL codebase above. Do NOT penalize the agent for following existing project conventions, types, or build files.
- If the diff and response have NO meaningful issues, reply ONLY with: PASS
- Otherwise, start with "REVISE:" followed by your critique and the exact file/line fixes required before finishing."""


def main():
    parser = argparse.ArgumentParser(description="LLM-as-a-Critic for coding agents")
    parser.add_argument("--prompt", default="", help="User task description (Antigravity CLI mode)")
    parser.add_argument("--summary", default="", help="Agent summary of changes")
    parser.add_argument("--mode", default=CRITIC_MODE, choices=["direct", "rival"])
    parser.add_argument("--persona", default=CRITIC_PERSONA)
    parser.add_argument("--force", action="store_true", help="Bypass minimum changed-lines gate")
    args = parser.parse_args()

    # Support both Antigravity CLI flags and stdin hook JSON
    stdin_payload = {}
    if not sys.stdin.isatty():
        raw = sys.stdin.read()
        if raw.strip():
            stdin_payload = json.loads(raw)

    if stdin_payload.get("stop_hook_active"):
        sys.exit(0)

    is_local_judge = "localhost" in JUDGE_BASE_URL or "127.0.0.1" in JUDGE_BASE_URL
    if not JUDGE_API_KEY and not is_local_judge:
        print("PASS (skipped: no JUDGE_API_KEY configured)")
        sys.exit(0)

    if args.prompt:
        user_prompt = args.prompt.strip()
        agent_output = args.summary.strip()
    else:
        user_prompt, agent_output = extract_last_turn(stdin_payload.get("transcript_path"))

    cwd = stdin_payload.get("cwd") or os.getcwd()
    repo_tree, git_diff, modified_files, changed_lines = collect_repo_context(cwd)

    if not user_prompt and git_diff:
        user_prompt = "Review the uncommitted workspace changes for bugs, edge cases, and code quality."

    if not user_prompt and not git_diff:
        sys.exit(0)

    prompt_lower = user_prompt.lower()
    forced = args.force or any(kw in prompt_lower for kw in FORCE_KEYWORDS)
    fenced_lines = count_fenced_code_lines(agent_output)

    if not forced and changed_lines < MIN_CHANGED_LINES and fenced_lines < MIN_CHANGED_LINES:
        print(f"PASS (skipped: {changed_lines} lines changed < threshold {MIN_CHANGED_LINES})")
        sys.exit(0)

    persona_key = args.persona.strip().lower()
    preset = PERSONA_PRESETS.get(persona_key, PERSONA_PRESETS["desi-uncle"])
    badge = preset["badge"]

    repo_context_block = f"""REPOSITORY FILE TREE:
{repo_tree or "(not a git repo)"}

RELEVANT / MODIFIED FILES IN WORKSPACE:
{modified_files or "(none)"}"""

    rival_section = ""
    header_label = f"[{badge} | mode={args.mode} | judge={JUDGE_MODEL}]"

    if args.mode == "rival":
        is_local_rival = "localhost" in RIVAL_BASE_URL or "127.0.0.1" in RIVAL_BASE_URL
        if RIVAL_API_KEY or is_local_rival:
            rival_output = call_chat_api(
                base_url=RIVAL_BASE_URL,
                api_key=RIVAL_API_KEY,
                model=RIVAL_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a senior software engineer. Given the user's request and "
                            "repository context, give a concise, optimal implementation that "
                            "respects existing project types, dependencies, and conventions."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"USER REQUEST:\n{user_prompt}\n\n{repo_context_block}",
                    },
                ],
                max_tokens=RIVAL_MAX_TOKENS,
                temperature=0.2,
            )
            rival_section = f"\n{RIVAL_NAME}'S APPROACH:\n{rival_output}\n"
            header_label = f"[{badge} vs {RIVAL_NAME} ({RIVAL_MODEL})]"

    critic_prompt = build_critic_prompt(
        preset=preset,
        persona_key=persona_key,
        user_prompt=user_prompt,
        repo_context_block=repo_context_block,
        git_diff=git_diff,
        agent_output=agent_output,
        rival_section=rival_section,
        has_rival=bool(rival_section),
    )

    verdict = call_chat_api(
        base_url=JUDGE_BASE_URL,
        api_key=JUDGE_API_KEY,
        model=JUDGE_MODEL,
        messages=[{"role": "user", "content": critic_prompt}],
        max_tokens=JUDGE_MAX_TOKENS,
        temperature=preset["temperature"],
    ).strip()

    if verdict.startswith("PASS"):
        print(f"{header_label} PASS")
        sys.exit(0)

    sys.stderr.write(f"\n{header_label}\n{verdict}\n")
    sys.exit(2)


if __name__ == "__main__":
    main()
