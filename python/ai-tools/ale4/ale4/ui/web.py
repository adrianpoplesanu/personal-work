"""Local Gradio UI: chat with RAG, free-form text continuation, and pairwise preference rating."""

from __future__ import annotations

from ale4.config import get_paths
from ale4.inference import Assistant, format_sources
from ale4.rate import candidate_questions, preference_rows, sample_pair
from ale4.utils import append_jsonl, read_jsonl


def launch(cfg: dict, checkpoint: str | None = None, share: bool = False) -> None:
    import gradio as gr

    assistant = Assistant(cfg, checkpoint)
    prefs_path = get_paths(cfg).prefs
    questions = candidate_questions(cfg)
    gen = cfg["generate"]

    def respond(message, history, use_rag, temperature):
        if not message.strip():
            return history, "", gr.update()
        text, contexts, _ = assistant.answer(message, use_rag=use_rag, temperature=temperature)
        history = (history or []) + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": text},
        ]
        return history, "", format_sources(contexts) or "(no passages used)"

    def continue_text(prompt, max_new_tokens, temperature):
        return prompt + assistant.complete(prompt, temperature=temperature, max_new_tokens=int(max_new_tokens))

    def new_pair(custom_question, use_rag):
        question = custom_question.strip() or (questions.pop() if questions else "")
        if not question:
            return None, "", "", "", "", "No generated questions left; type one above."
        sample = sample_pair(assistant, question, use_rag=use_rag)
        return sample, question, format_sources(sample["contexts"]), sample["a"], sample["b"], ""

    def record(sample, choice, custom_answer):
        if sample is None:
            return "Generate a pair first.", custom_answer
        try:
            rows = preference_rows(sample, choice, custom_answer)
        except ValueError as exc:
            return str(exc), custom_answer
        append_jsonl(prefs_path, rows)
        return f"Saved. {len(read_jsonl(prefs_path))} preferences total.", ""

    def chatbot(**kwargs):
        try:
            return gr.Chatbot(type="messages", **kwargs)
        except TypeError:
            return gr.Chatbot(**kwargs)

    with gr.Blocks(title=f"ale4 · {cfg['project']}") as demo:
        gr.Markdown(f"## ale4 · {cfg['title']}\nModel: `{assistant.checkpoint or cfg.get('pretrained', {}).get('model_name')}` ({cfg['mode']})")
        with gr.Tab("Chat"):
            bot = chatbot(height=420)
            with gr.Row():
                box = gr.Textbox(placeholder="Ask a question…", scale=5, show_label=False)
                send = gr.Button("Send", variant="primary", scale=1)
            with gr.Row():
                use_rag = gr.Checkbox(value=gen["use_rag"], label="Use retrieved passages (RAG)")
                temp = gr.Slider(0.0, 1.5, value=gen["temperature"], step=0.05, label="Temperature")
            sources = gr.Textbox(label="Passages used", lines=5, interactive=False)
            for trigger in (box.submit, send.click):
                trigger(respond, [box, bot, use_rag, temp], [bot, box, sources])

        with gr.Tab("Continue text"):
            prompt = gr.Textbox(label="Prompt", lines=4, value="Alice was beginning to get very tired")
            with gr.Row():
                max_new = gr.Slider(16, 512, value=gen["max_new_tokens"], step=16, label="Max new tokens")
                temp2 = gr.Slider(0.0, 1.5, value=gen["temperature"], step=0.05, label="Temperature")
            go = gr.Button("Generate", variant="primary")
            output = gr.Textbox(label="Output", lines=10)
            go.click(continue_text, [prompt, max_new, temp2], output)

        with gr.Tab("Rate (for DPO)"):
            sample_state = gr.State(None)
            with gr.Row():
                custom_q = gr.Textbox(label="Custom question (leave empty to use a generated one)", scale=4)
                rate_rag = gr.Checkbox(value=gen["use_rag"], label="RAG", scale=1)
            new_btn = gr.Button("New pair", variant="primary")
            question_box = gr.Textbox(label="Question", interactive=False)
            ctx_box = gr.Textbox(label="Passages", lines=4, interactive=False)
            with gr.Row():
                ans_a = gr.Textbox(label="Answer A", lines=6, interactive=False)
                ans_b = gr.Textbox(label="Answer B", lines=6, interactive=False)
            with gr.Row():
                a_btn = gr.Button("A is better")
                b_btn = gr.Button("B is better")
            custom_answer = gr.Textbox(label="Both bad? Write a better answer", lines=3)
            custom_btn = gr.Button("Save my answer as preferred")
            status = gr.Markdown()

            new_btn.click(new_pair, [custom_q, rate_rag], [sample_state, question_box, ctx_box, ans_a, ans_b, status])
            a_btn.click(lambda s, c: record(s, "a", c), [sample_state, custom_answer], [status, custom_answer])
            b_btn.click(lambda s, c: record(s, "b", c), [sample_state, custom_answer], [status, custom_answer])
            custom_btn.click(lambda s, c: record(s, "custom", c), [sample_state, custom_answer], [status, custom_answer])

    demo.launch(server_name=cfg["web"]["host"], server_port=cfg["web"]["port"], share=share)
