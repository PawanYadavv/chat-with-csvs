import ChartRenderer from "./ChartRenderer.jsx";

// Renders a single message. The backend's response decides what's inside:
//   * text     -> a paragraph
//   * chart    -> a Plotly chart (handed to ChartRenderer)
//   * both     -> text + chart
// This is where the "text vs chart" decision from the backend is honored.
export default function MessageBubble({ message }) {
  const { role, text, chart } = message;

  return (
    <div className={`bubble ${role}`}>
      {text && <p>{text}</p>}
      {chart && <ChartRenderer chart={chart} />}
    </div>
  );
}
