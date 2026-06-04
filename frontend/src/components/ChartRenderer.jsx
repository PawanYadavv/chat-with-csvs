import createPlotlyComponent from "react-plotly.js/factory";
import Plotly from "plotly.js-dist-min";

// Build the Plot component from the lightweight Plotly bundle. Using the
// factory (instead of the default react-plotly.js import) plays nicely with
// Vite and keeps the bundle smaller.
const Plot = createPlotlyComponent(Plotly);

// The ONLY component that knows about Plotly. It receives the chart payload
// from the backend ({ type, plotly_json }) and feeds plotly_json.data and
// plotly_json.layout straight into <Plot> — exactly the contract the backend
// produces. No translation needed.
export default function ChartRenderer({ chart }) {
  const figure = chart.plotly_json || {};

  return (
    <Plot
      data={figure.data || []}
      layout={{
        ...(figure.layout || {}),
        autosize: true,
        margin: { t: 40, r: 10, b: 40, l: 50 },
      }}
      useResizeHandler
      style={{ width: "100%", height: "360px" }}
      config={{ displayModeBar: false, responsive: true }}
    />
  );
}
