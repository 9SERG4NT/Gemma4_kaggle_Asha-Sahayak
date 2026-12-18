"""Gradio theme: light-green buttons everywhere."""
import gradio as gr

# Light-green buttons everywhere (Gradio's own buttons included).
THEME = gr.themes.Soft(
    primary_hue="green",
    secondary_hue="green",
    neutral_hue="gray",
    font=["Inter", "ui-sans-serif", "system-ui"],
).set(
    button_primary_background_fill="#86EFAC",
    button_primary_background_fill_hover="#4ADE80",
    button_primary_text_color="#04241A",
    button_primary_border_color="#86EFAC",
    button_secondary_background_fill="#DCFCE7",
    button_secondary_background_fill_hover="#BBF7D0",
    button_secondary_text_color="#0F5132",
    button_secondary_border_color="#BBF7D0",
    input_border_color="#E1EAE4",
    input_border_color_focus="#4ADE80",
    block_radius="18px",
)
