"""Patch a task-local Swift copy to preserve explicit ZoomAgent loss masks."""

from __future__ import annotations

import inspect
from pathlib import Path


def replace_once(path: Path, old: str, new: str, tag: str) -> None:
    text = path.read_text()
    if new in text:
        print(f"[{tag}] already patched: {path}", flush=True)
        return
    if old not in text:
        raise SystemExit(f"[{tag}] expected source block not found: {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"[{tag}] patched: {path}", flush=True)


def patch_explicit_zero_loss() -> None:
    import swift.loss_scale.base as loss_base

    path = Path(inspect.getfile(loss_base))
    old = """                loss = messages[2 * i + 1].get('loss')
                if loss == 0.0:
                    loss = None
                assert context == messages[2 * i + 1]['content']
"""
    new = """                # Preserve an explicitly supplied zero/False mask.  Only a
                # missing key means that the base loss strategy should decide.
                loss = messages[2 * i + 1].get('loss')
                assert context == messages[2 * i + 1]['content']
"""
    replace_once(path, old, new, "zoom_explicit_zero_loss")


def patch_tool_call_loss() -> None:
    from swift.template import Template

    path = Path(inspect.getfile(Template))
    old = """                tool_content = self.agent_template._format_tool_calls(messages[i_start:i + 1])
                messages[i_start:i + 1] = [{'role': 'assistant', 'content': tool_content}]
                i = i_start + 1
"""
    new = """                source_tool_calls = messages[i_start:i + 1]
                tool_content = self.agent_template._format_tool_calls(source_tool_calls)
                converted = {'role': 'assistant', 'content': tool_content}
                explicit_losses = [message['loss'] for message in source_tool_calls if 'loss' in message]
                if explicit_losses:
                    if len(explicit_losses) != len(source_tool_calls):
                        raise ValueError('Mixed explicit/missing loss masks in consecutive tool calls')
                    first_loss = explicit_losses[0]
                    if any(loss != first_loss for loss in explicit_losses[1:]):
                        raise ValueError('Conflicting loss masks in consecutive tool calls')
                    converted['loss'] = first_loss
                messages[i_start:i + 1] = [converted]
                i = i_start + 1
"""
    replace_once(path, old, new, "zoom_tool_call_loss")


def main() -> None:
    patch_explicit_zero_loss()
    patch_tool_call_loss()


if __name__ == "__main__":
    main()

