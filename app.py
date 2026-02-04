"""
Desktop UI for the personal assistant.
Run with: python app.py
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import font as tkfont
from tkinter import scrolledtext

# Import assistant components (CLI loop only runs when chatbot.py is __main__)
from langchain_core.messages import HumanMessage

from chatbot import ASSISTANT_NAME, USER_NAME, graph


def _get_reply_from_result(messages) -> str:
    """Extract the assistant's text reply; use last AI content or last tool result so we always show something after tool use."""
    if not messages:
        return ""
    # Prefer the last message with content (after tools we may have AIMessage or ToolMessage last)
    for msg in reversed(messages):
        if hasattr(msg, "content") and msg.content and str(msg.content).strip():
            return msg.content.strip()
    last = messages[-1]
    if hasattr(last, "content"):
        return (last.content or "").strip() or "Done."
    return str(last).strip() or "Done."


# -----------------------------------------------------------------------------
# Chat UI
# -----------------------------------------------------------------------------

# Colors (dark theme)
BG_DARK = "#1e1e2e"
BG_CHAT = "#181825"
BG_USER = "#313244"
BG_ASSISTANT = "#45475a"
FG = "#cdd6f4"
ACCENT = "#89b4fa"
FONT_FAMILY = "Segoe UI"
FONT_SIZE = 11


class ChatApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{ASSISTANT_NAME} – Personal Assistant")
        self.geometry("720x520")
        self.minsize(400, 300)
        self.configure(bg=BG_DARK)

        self._messages: list = []
        self._reply_queue: queue.Queue = queue.Queue()
        self._pending = False

        self._build_ui()
        self._show_welcome()
        self.after(100, self._process_reply_queue)

    def _build_ui(self) -> None:
        # Chat history
        chat_frame = tk.Frame(self, bg=BG_DARK, padx=12, pady=8)
        chat_frame.pack(fill=tk.BOTH, expand=True)

        self._chat = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            font=(FONT_FAMILY, FONT_SIZE),
            bg=BG_CHAT,
            fg=FG,
            insertbackground=FG,
            relief=tk.FLAT,
            padx=12,
            pady=12,
        )
        self._chat.pack(fill=tk.BOTH, expand=True)
        self._chat.configure(state=tk.DISABLED)

        # Tags for styling
        self._chat.tag_configure("user", background=BG_USER, foreground=FG, spacing1=4, spacing3=4, lmargin1=8, rmargin=8)
        self._chat.tag_configure("assistant", background=BG_ASSISTANT, foreground=FG, spacing1=4, spacing3=4, lmargin1=8, rmargin=8)
        self._chat.tag_configure("label", foreground=ACCENT, font=(FONT_FAMILY, FONT_SIZE, "bold"))

        # Input area
        input_frame = tk.Frame(self, bg=BG_DARK, padx=12, pady=8)
        input_frame.pack(fill=tk.X)

        self._entry = tk.Entry(
            input_frame,
            font=(FONT_FAMILY, FONT_SIZE),
            bg=BG_CHAT,
            fg=FG,
            insertbackground=FG,
            relief=tk.FLAT,
        )
        self._entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=10, ipadx=12, padx=(0, 8))
        self._entry.bind("<Return>", lambda e: self._on_send())
        self._entry.focus_set()

        self._send_btn = tk.Button(
            input_frame,
            text="Send",
            font=(FONT_FAMILY, FONT_SIZE, "bold"),
            bg=ACCENT,
            fg=BG_DARK,
            activebackground="#b4befe",
            activeforeground=BG_DARK,
            relief=tk.FLAT,
            cursor="hand2",
            command=self._on_send,
        )
        self._send_btn.pack(side=tk.RIGHT, ipadx=16, ipady=8)

    def _show_welcome(self) -> None:
        greeting = f"Hi{f', {USER_NAME}' if USER_NAME else ''}! I'm {ASSISTANT_NAME}, your personal assistant."
        sub = "I can help with your calendar, weather, files, time, and more. Type below and press Enter or Send."
        self._append_message("", greeting, is_user=False, is_system=True)
        self._append_message("", sub, is_user=False, is_system=True)

    def _append_message(self, label: str, text: str, is_user: bool, is_system: bool = False) -> None:
        self._chat.configure(state=tk.NORMAL)
        if label:
            self._chat.insert(tk.END, label + "\n", "label")
        tag = "user" if is_user else "assistant"
        self._chat.insert(tk.END, text.strip() + "\n\n", tag)
        self._chat.configure(state=tk.DISABLED)
        self._chat.see(tk.END)

    def _on_send(self) -> None:
        raw = self._entry.get().strip()
        if not raw or self._pending:
            return
        self._entry.delete(0, tk.END)
        self._append_message("You:\n", raw, is_user=True)
        self._pending = True
        self._send_btn.configure(state=tk.DISABLED, text="...")
        self._entry.configure(state=tk.DISABLED)
        threading.Thread(target=self._run_assistant, args=(raw,), daemon=True).start()

    def _run_assistant(self, user_text: str) -> None:
        try:
            self._messages.append(HumanMessage(content=user_text))
            result = graph.invoke({"messages": self._messages})
            self._messages = result["messages"]
            reply = _get_reply_from_result(self._messages)
        except Exception as e:
            reply = f"Sorry, something went wrong: {e}"
        self._reply_queue.put(reply)

    def _process_reply_queue(self) -> None:
        try:
            while True:
                reply = self._reply_queue.get_nowait()
                self._append_message(f"{ASSISTANT_NAME}:\n", reply, is_user=False)
                self._pending = False
                self._send_btn.configure(state=tk.NORMAL, text="Send")
                self._entry.configure(state=tk.NORMAL)
                self._entry.focus_set()
        except queue.Empty:
            pass
        self.after(200, self._process_reply_queue)


def main() -> None:
    app = ChatApp()
    app.mainloop()


if __name__ == "__main__":
    main()
