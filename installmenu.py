#!/usr/bin/env python3

import re
import shutil
import sys
from datetime import datetime

# Optional ANSI colors (set USE_COLOR = False if piping/logging)
USE_COLOR = True
C_RESET = "\033[0m" if USE_COLOR else ""
C_BOLD = "\033[1m" if USE_COLOR else ""
C_DIM = "\033[2m" if USE_COLOR else ""
C_GREEN = "\033[32m" if USE_COLOR else ""
C_RED = "\033[31m" if USE_COLOR else ""
C_CYAN = "\033[36m" if USE_COLOR else ""
C_BLUE = "\033[34m" if USE_COLOR else ""
C_BOLDPURPLE = "\033[35m" if USE_COLOR else ""

# Define configuration sections and their items (Label, Variable)
CONFIG_GROUPS = [
    ("GNOME Desktop", [
        ("Configure keyboard & Min/Max", "KEYBOARD_CONFIGURE"),
        ("Dash to Panel extension", "GNOME_EXTENSION_DASH_TO_PANEL"),
        ("IntelliHide panel", "GNOME_INTELLIHIDE"),
        ("Dynamic panel length", "GNOME_PANEL_LENGTH_DYNAMIC"),
        ("Hide overview on startup", "GNOME_HIDE_OVERVIEW"),
        ("Caffeine extension", "GNOME_EXTENSION_CAFFEINE"),
    ]),
    ("Virtualization", [
        ("Virtualization (QEMU)", "VIRT_INSTALL"),
        ("QEMU PPC/SPARC/ARM/RISC-V/S390", "QEMU_EMULATORS"),
        ("Docker", "DOCKER_INSTALL"),
    ]),
    ("Forensics & Networking", [
        ("Forensics tools", "FORTOOLS_INSTALL"),
        ("Network tools", "NETTOOLS_INSTALL"),
        ("System tools", "SYSTOOLS_INSTALL"),
    ]),
    ("Hacking & Reverse Eng.", [
        ("Debian Backports", "BACKPORTS_INSTALL"),
        ("Hardware hacking tools", "HWHACKTOOLS_INSTALL"),
        ("Sigrok & PulseView", "PULSEVIEW_INSTALL"),
        ("Hashcat", "HASHCAT_INSTALL"),
        ("Reverse engineering tools", "REVERSETOOLS_INSTALL"),
        ("Ghidra", "GHIDRA_INSTALL"),
        ("Volatility", "VOLATILITY_INSTALL"),
        ("Autopsy + Sleuthkit", "AUTOPSY_INSTALL"),
        ("Python webserver on-demand", "PYTHON_WEBSERVER_INSTALL"),
        ("RT809 programmer (Linux)", "RT809_LINUX_INSTALL"),
        ("IMSProg GUI EEPROM tool", "FP_IMSPROG_INSTALL"),
    ]),
    ("Firmware Emulation", [
        ("Firmware Analysis Toolkit (FAT)", "FIRMWARE_ANALYSIS_TOOLKIT_INSTALL"),
        ("Firmadyne toolkit", "FIRMADYNE_INSTALL"),
    ]),
    ("Development", [
        ("Debian dev tools", "DEVTOOLS_INSTALL"),
        ("Cross compilers", "CROSS_COMPILERS_INSTALL"),
        ("Open Java JDK & JRE", "JDK_JRE_INSTALL"),
        ("Linux headers", "LINUX_HEADERS_INSTALL"),
        ("JupyterLab", "JUPYTER_INSTALL"),
        ("Flatpak dev tools", "FP_DEVTOOLS_INSTALL"),
        ("Go language support", "GO_INSTALL"),
        ("Python environment", "PYTHON_INSTALL"),
    ]),
    ("User Tools", [
        ("Debian user tools", "USERTOOLS_INSTALL"),
        ("Audio & video tools", "AVTOOLS_INSTALL"),
        ("Additional user tools", "ADDITIONALTOOLS_INSTALL"),
        ("YT-DLP", "YTDLP_INSTALL"),
        ("Flatpak user tools", "FP_USERTOOLS_INSTALL"),
        ("Flatpak electronics tools", "FP_ELECTRONICSTOOLS_INSTALL"),
        ("Flatpak 3D tools", "FP_3DTOOLS_INSTALL"),
    ]),
    ("Microsoft Integration", [
        ("Microsoft APT repo", "MICROSOFT_APT"),
        ("PowerShell", "PWSH_INSTALL"),
    ]),
    ("NVIDIA Drivers", [
        ("NVIDIA drivers", "NVIDIA_INSTALL"),
    ]),
]

# Contiguous column splits for 3-column mode so numbering stays sequential per column
THREE_COL_GROUPS = [
    [
        "GNOME Desktop",
        "Virtualization",
        "Forensics & Networking",
    ],
    [
        "Hacking & Reverse Eng.",
        "Firmware Emulation",
        "Development",
    ],
    [
        "User Tools",
        "Microsoft Integration",
        "NVIDIA Drivers",
    ],
]

# Mapping of features to their required dependency packages
DEPENDENCIES = {
    "HWHACKTOOLS_INSTALL": ["BACKPORTS_INSTALL", "YTDLP_INSTALL", "DEVTOOLS_INSTALL"],
    "PULSEVIEW_INSTALL": ["BACKPORTS_INSTALL", "DEVTOOLS_INSTALL"],
    "HASHCAT_INSTALL": ["DEVTOOLS_INSTALL"],
    "REVERSETOOLS_INSTALL": ["DEVTOOLS_INSTALL", "GHIDRA_INSTALL", "DOCKER_INSTALL"],
    "FIRMWARE_ANALYSIS_TOOLKIT_INSTALL": [
        "VIRT_INSTALL", "DOCKER_INSTALL", "QEMU_EMULATORS", "PYTHON_INSTALL",
        "GHIDRA_INSTALL", "DEVTOOLS_INSTALL", "REVERSETOOLS_INSTALL",
    ],
    "NETTOOLS_INSTALL": ["DEVTOOLS_INSTALL"],
    "USERTOOLS_INSTALL": ["PYTHON_INSTALL", "YTDLP_INSTALL"],
    "FORTOOLS_INSTALL": ["PYTHON_INSTALL", "ADDITIONALTOOLS_INSTALL"],
    "DEVTOOLS_INSTALL": ["PYTHON_INSTALL", "ADDITIONALTOOLS_INSTALL", "JDK_JRE_INSTALL", "LINUX_HEADERS_INSTALL"],
    "FP_DEVTOOLS_INSTALL": ["PYTHON_INSTALL"],
    "PWSH_INSTALL": ["MICROSOFT_APT"],
    "VOLATILITY_INSTALL": ["PYTHON_INSTALL"],
    "JUPYTER_INSTALL": ["PYTHON_INSTALL"],
    "YTDLP_INSTALL": ["PYTHON_INSTALL"],
    "QEMU_EMULATORS": ["VIRT_INSTALL"],
    "GNOME_INTELLIHIDE": ["GNOME_EXTENSION_DASH_TO_PANEL"],
    "GNOME_PANEL_LENGTH_DYNAMIC": ["GNOME_EXTENSION_DASH_TO_PANEL"],
    "GNOME_HIDE_OVERVIEW": ["GNOME_EXTENSION_DASH_TO_PANEL"],
    "AUTOPSY_INSTALL": ["DEVTOOLS_INSTALL", "DOCKER_INSTALL"],
    "GHIDRA_INSTALL": ["PYTHON_INSTALL", "JDK_JRE_INSTALL"],
    "CROSS_COMPILERS_INSTALL": ["DEVTOOLS_INSTALL"],
    "PYTHON_WEBSERVER_INSTALL": ["PYTHON_INSTALL"],
}

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def visible_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def pad_visible(s: str, width: int) -> str:
    diff = width - visible_len(s)
    return s + (" " * max(0, diff))


def clear_screen():
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def load_env(filepath=".env"):
    """Reads the environment file line by line."""
    try:
        with open(filepath, "r") as f:
            return f.readlines()
    except FileNotFoundError:
        print(f"Error: Could not find '{filepath}'. Place the script in the same folder.")
        sys.exit(1)


def extract_values(lines):
    """Parses current key-value pairs from file contents."""
    data = {}
    for line in lines:
        match = re.match(r'^\s*([A-Za-z0-9_]+)\s*=\s*["\']?([^"\']*)["\']?', line)
        if match:
            data[match.group(1)] = match.group(2)
    return data


def update_var_in_lines(lines, var_name, new_val):
    """Updates any variable's value while retaining original formatting, or appends it if absent."""
    pattern = re.compile(rf'^(\s*{var_name}\s*=\s*["\']?).*?(["\']?\s*(?:#.*)?)$')
    for i, line in enumerate(lines):
        if re.match(rf'^\s*{var_name}\s*=', line):
            lines[i] = pattern.sub(rf'\g<1>{new_val}\g<2>', line)
            return
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    lines.append(f'{var_name}="{new_val}"\n')


def update_env_version(lines):
    """Updates the ENV_VERSION variable with the current timestamp upon save."""
    now_iso = datetime.now().astimezone().isoformat(timespec="seconds")
    update_var_in_lines(lines, "ENV_VERSION", now_iso)


def update_preset_status(lines, intended_preset="Custom"):
    """
    Sets PRESET_SELECTED to 'All' if every feature variable is set to 'Yes'.
    Otherwise, sets it to intended_preset.
    """
    env_data = extract_values(lines)
    all_vars = {var_name for _, items in CONFIG_GROUPS for _, var_name in items}
    if all(env_data.get(v, "No") == "Yes" for v in all_vars):
        update_var_in_lines(lines, "PRESET_SELECTED", "All")
    else:
        update_var_in_lines(lines, "PRESET_SELECTED", intended_preset)


def save_env(lines, filepath=".env"):
    """Writes updated lines back to the environment file."""
    update_env_version(lines)
    with open(filepath, "w") as f:
        f.writelines(lines)
    print("\n[+] Configuration saved successfully.")


def enforce_dependencies(lines, last_action_var=None, last_action_val=None):
    """
    Enforces feature package dependencies:
    1. If a required dependency is explicitly turned OFF ('No'), automatically turn OFF any tool that depends on it.
    2. If a tool is enabled ('Yes'), transitively enable all of its required dependencies.
    """
    env_data = extract_values(lines)

    # 1. BFS disable so transitive chains don't skip sibling dependents
    if last_action_var and last_action_val == "No":
        queue = [last_action_var]
        seen = set()
        while queue:
            current = queue.pop(0)
            if current in seen:
                continue
            seen.add(current)
            for dep_var, req_vars in DEPENDENCIES.items():
                if env_data.get(dep_var, "No") == "Yes" and current in req_vars:
                    update_var_in_lines(lines, dep_var, "No")
                    env_data[dep_var] = "No"
                    queue.append(dep_var)

    # 2. Transitively enable required dependencies
    changed = True
    while changed:
        changed = False
        env_data = extract_values(lines)
        for dep_var, req_vars in DEPENDENCIES.items():
            if env_data.get(dep_var, "No") == "Yes":
                for req in req_vars:
                    if env_data.get(req, "No") != "Yes":
                        update_var_in_lines(lines, req, "Yes")
                        env_data[req] = "Yes"
                        changed = True


def set_all_values(lines, new_val):
    """Bulk sets all defined variables in CONFIG_GROUPS to target value."""
    for _, items in CONFIG_GROUPS:
        for _, var_name in items:
            update_var_in_lines(lines, var_name, new_val)
    enforce_dependencies(lines)
    update_preset_status(lines, intended_preset="Custom")


def toggle_all_values(lines):
    """Toggles all variables between 'Yes' and 'No'."""
    env_data = extract_values(lines)
    all_vars = {var_name for _, items in CONFIG_GROUPS for _, var_name in items}
    new_val = "No" if all(env_data.get(v, "No") == "Yes" for v in all_vars) else "Yes"
    set_all_values(lines, new_val)


def apply_preset(lines, target_group_titles, explicit_vars=None, preset_name="Custom"):
    """Sets target groups and explicit variables to 'Yes', disabling others."""
    enabled_vars = set(explicit_vars or ())
    all_vars = set()
    for group_title, items in CONFIG_GROUPS:
        for _, var_name in items:
            all_vars.add(var_name)
            if group_title in target_group_titles:
                enabled_vars.add(var_name)
    for var_name in all_vars:
        update_var_in_lines(lines, var_name, "Yes" if var_name in enabled_vars else "No")
    enforce_dependencies(lines)
    update_preset_status(lines, intended_preset=preset_name)


def toggle_vars(lines, var_names):
    """Toggles a specific set of variables while leaving unrelated options untouched."""
    env_data = extract_values(lines)
    new_val = "No" if all(env_data.get(var, "No") == "Yes" for var in var_names) else "Yes"
    for var in var_names:
        update_var_in_lines(lines, var, new_val)
    enforce_dependencies(lines)
    update_preset_status(lines, intended_preset="Custom")


def build_group_blocks(env_data):
    """Builds numbered render blocks in sequential 1..N order and returns (blocks, option_map)."""
    option_map = {}
    blocks = []
    index = 1

    for group_title, items in CONFIG_GROUPS:
        lines = [f"{C_CYAN}{C_BOLD}── {group_title} ──{C_RESET}"]
        for label, var_name in items:
            status = env_data.get(var_name, "N/A")
            if status == "Yes":
                badge = f"{C_GREEN}Yes{C_RESET}"
            elif status == "No":
                badge = f"{C_RED}No{C_RESET}"
            else:
                badge = f"{C_DIM}N/A{C_RESET}"
            lines.append(f"{C_DIM}{index:2d}.{C_RESET} {label} [{badge}]")
            option_map[index] = var_name
            index += 1
        blocks.append((group_title, lines))

    return blocks, option_map


def pack_into_columns(blocks, num_cols: int):
    """Packs group blocks in contiguous reading order so numbers stay sequential per column."""
    if num_cols == 1:
        col = []
        for _, block in blocks:
            if col:
                col.append("")
            col.extend(block)
        return [col]

    if num_cols == 2:
        total_lines = sum(len(b) for _, b in blocks)
        target = total_lines // 2
        cols = [[], []]
        current = 0
        switched = False
        for _, block in blocks:
            if not switched and current >= target and cols[0]:
                switched = True
            idx = 1 if switched else 0
            if cols[idx]:
                cols[idx].append("")
            cols[idx].extend(block)
            current += len(block)
        return cols

    block_by_title = {title: block for title, block in blocks}
    cols = [[], [], []]
    placed = set()

    for c_idx, titles in enumerate(THREE_COL_GROUPS):
        for title in titles:
            block = block_by_title.get(title)
            if block is None:
                continue
            if cols[c_idx]:
                cols[c_idx].append("")
            cols[c_idx].extend(block)
            placed.add(title)

    for title, block in blocks:
        if title not in placed:
            c_idx = min(range(3), key=lambda i: len(cols[i]))
            if cols[c_idx]:
                cols[c_idx].append("")
            cols[c_idx].extend(block)

    return cols


def render_grid(blocks, term_width: int, force_cols: int | None = None):
    if force_cols in (1, 2, 3):
        num_cols = force_cols
    elif term_width >= 155:
        num_cols = 3
    elif term_width >= 95:
        num_cols = 2
    else:
        num_cols = 1

    cols = pack_into_columns(blocks, num_cols)
    gutter = " "
    col_width = max(1, (term_width - len(gutter) * (num_cols - 1)) // num_cols)
    max_rows = max(len(c) for c in cols)

    rendered = []
    for r in range(max_rows):
        row_cells = []
        for c in range(num_cols):
            cell = cols[c][r] if r < len(cols[c]) else ""
            if visible_len(cell) > col_width:
                plain = ANSI_RE.sub("", cell)
                cell = plain[: max(0, col_width - 1)] + "…"
            row_cells.append(pad_visible(cell, col_width))
        rendered.append(gutter.join(row_cells))

    return "\n".join(rendered), num_cols


def main():
    filepath = ".env"
    lines = load_env(filepath)
    enforce_dependencies(lines)
    force_cols = None  # None = auto, or 1/2/3 via [C]

    while True:
        clear_screen()
        env_data = extract_values(lines)
        term_width = shutil.get_terminal_size((120, 40)).columns

        preset_selected = env_data.get("PRESET_SELECTED", "Custom")
        grub_timeout = env_data.get("GRUB_TIMEOUT", "N/A")
        enabled_count = sum(
            1 for _, items in CONFIG_GROUPS for _, v in items if env_data.get(v) == "Yes"
        )
        total_count = sum(len(items) for _, items in CONFIG_GROUPS)

        blocks, option_map = build_group_blocks(env_data)
        grid, active_cols = render_grid(blocks, term_width, force_cols=force_cols)

        mode_label = f"{active_cols}-col" + (" (auto)" if force_cols is None else "")
        print(
            f"{C_BOLD}Environment Config{C_RESET}  "
            f"[{C_CYAN}{preset_selected}{C_RESET}]  "
            f"[GRUB: {grub_timeout}s]  "
            f"[{enabled_count}/{total_count} enabled]  "
            f"{C_DIM}[{mode_label} @ {term_width}w]{C_RESET}"
        )
        print("─" * min(term_width, 160))
        print(grid)
        print("─" * min(term_width, 160))

        print(
            f"  {C_CYAN}{C_BOLD}Presets:{C_RESET} \n    [A]{C_RESET} Toggle All \t\t[D] Development Preset  \t[F] Firmware Preset \n"
            "    [G] Toggle GNOME Config  \t[H] Hacking preset \t\t[M] Toggle Microsoft \n"
            "    [N] Networking Preset  \t[P] Productivity Preset  \t[R] Reverse Engineering Preset\n"
        )
        print(
            f"  {C_CYAN}{C_BOLD}Actions:{C_RESET} \n    [1-{total_count}] Toggle item  [T] GRUB timeout ({grub_timeout}s)  "
            "[C] Cycle cols (auto/1/2/3)  [S] Save  [Q] Quit"
        )

        choice = input("\nSelect option: ").strip().lower()

        if choice == "s":
            save_env(lines, filepath)
            break
        elif choice == "q":
            print("Exiting without saving.")
            break
        elif choice == "c":
            order = [None, 2, 3, 1]
            force_cols = order[(order.index(force_cols) + 1) % len(order)]
        elif choice == "a":
            toggle_all_values(lines)
        elif choice == "h":
            apply_preset(
                lines,
                [
                    "GNOME Desktop", "Virtualization", "Forensics & Networking",
                    "Hacking & Reverse Eng.", "Development",
                ],
                explicit_vars={
                    "FP_ELECTRONICSTOOLS_INSTALL", "FP_3DTOOLS_INSTALL",
                    "GHIDRA_INSTALL", "FP_IMSPROG_INSTALL",
                },
                preset_name="Hacking",
            )
        elif choice == "f":
            apply_preset(lines, ["Firmware Emulation", "GNOME Desktop"], preset_name="Firmware Emulation")
        elif choice == "d":
            apply_preset(lines, ["Development", "GNOME Desktop"], 
            explicit_vars={"GHIDRA_INSTALL"},
            preset_name="Development")
        elif choice == "r":
            apply_preset(
                lines,
                ["GNOME Desktop", "Virtualization", "Development"],
                explicit_vars={"VOLATILITY_INSTALL", "REVERSETOOLS_INSTALL", "HASHCAT_INSTALL"},
                preset_name="Reverse Engineering",
            )
        elif choice == "p":
            apply_preset(lines, ["GNOME Desktop", "User Tools"], preset_name="Productivity")
        elif choice == "m":
            toggle_vars(lines, ["MICROSOFT_APT", "PWSH_INSTALL"])
        elif choice == "n":
            apply_preset(
                lines,
                ["GNOME Desktop"],
                explicit_vars={"NETTOOLS_INSTALL", "SYSTOOLS_INSTALL", "PYTHON_INSTALL"},
                preset_name="Networking",
            )
        elif choice == "g":
            toggle_vars(lines, [
                "KEYBOARD_CONFIGURE", "GNOME_EXTENSION_DASH_TO_PANEL", "GNOME_INTELLIHIDE",
                "GNOME_PANEL_LENGTH_DYNAMIC", "GNOME_HIDE_OVERVIEW", "GNOME_EXTENSION_CAFFEINE",
            ])
        elif choice == "t":
            val = input(f"\nEnter GRUB Timeout in seconds (0-10, current: {grub_timeout}): ").strip()
            if val.isdigit() and 0 <= int(val) <= 10:
                update_var_in_lines(lines, "GRUB_TIMEOUT", val)
            else:
                input("\nInvalid value! Must be 0-10. Press Enter...")
        elif choice.isdigit() and int(choice) in option_map:
            var_to_toggle = option_map[int(choice)]
            current_val = env_data.get(var_to_toggle, "No")
            new_val = "No" if current_val == "Yes" else "Yes"
            update_var_in_lines(lines, var_to_toggle, new_val)
            enforce_dependencies(lines, last_action_var=var_to_toggle, last_action_val=new_val)
            update_preset_status(lines, intended_preset="Custom")
        else:
            input("\nInvalid choice. Press Enter to try again...")


if __name__ == "__main__":
    main()