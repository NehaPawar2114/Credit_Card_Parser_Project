import React, { useState } from "react";

function humanNumber(n) {
  try {
    return Number(n).toLocaleString(undefined, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  } catch (e) {
    return n;
  }
}

function App() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  async function uploadFile(f) {
    setLoading(true);
    setError(null);
    setResult(null);

    const fd = new FormData();
    fd.append("file", f);

    try {
      const res = await fetch("https://credit-card-parser.onrender.com/parse", {  
        method: "POST",
        body: fd,
      });
      const json = await res.json();
      if (json.success) setResult(json.data);
      else setError(json.error || "Parsing failed");
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  }

  function onFileChange(e) {
    const f = e.target.files[0];
    if (!f) return;
    setFile(f);
    uploadFile(f);
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-4xl mx-auto bg-white rounded-2xl shadow p-6">
        <h1 className="text-2xl font-bold mb-2">Credit Card Statement Parser</h1>
        <p className="text-sm text-gray-600 mb-4">
          Upload a PDF statement to extract structured data.
        </p>

        <label className="flex flex-col items-center px-4 py-6 bg-white text-blue rounded-lg shadow-lg tracking-wide uppercase border border-blue cursor-pointer hover:bg-blue-50">
          <svg
            className="w-8 h-8"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V7"
            />
          </svg>
          <span className="mt-2 text-base leading-normal">Select a PDF</span>
          <input
            type="file"
            accept=".pdf"
            onChange={onFileChange}
            className="hidden"
          />
        </label>

        {loading && <div className="mt-4">Parsing... please wait</div>}
        {error && <div className="mt-4 text-red-600">Error: {error}</div>}

        {result && (
          <div className="mt-6">
            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 border rounded">
                <h3 className="font-semibold">Summary</h3>
                <div className="text-sm mt-2">
                  <div><strong>Issuer:</strong> {result.issuer}</div>
                  <div><strong>Card (last4):</strong> {result.card_last4}</div>
                  <div>
                    <strong>Due Date:</strong>{" "}
                    {result.due_date}
                  </div>
                  <div>
                    <strong>Credit limit:</strong>{" "}
                    {result.credit_limit
                      ? `₹${humanNumber(result.credit_limit)}`
                      : "—"}
                  </div>
                </div>
              </div>

              <div className="p-4 border rounded">
                <h3 className="font-semibold">Actions</h3>
                <div className="mt-2">
                  <button
                    className="px-3 py-2 bg-blue-600 text-white rounded mr-2"
                    onClick={() =>
                      navigator.clipboard.writeText(
                        JSON.stringify(result, null, 2)
                      )
                    }
                  >
                    Copy JSON
                  </button>
                  <a
                    className="px-3 py-2 bg-gray-200 rounded"
                    href={`data:application/json;chatset=utf-8,${encodeURIComponent(
                      JSON.stringify(result, null, 2)
                    )}`}
                    download="parsed.json"
                  >
                    Download JSON
                  </a>
                </div>
              </div>
            </div>

            <div className="mt-6">
              <h3 className="font-semibold">Raw JSON</h3>
              <pre className="bg-gray-100 p-4 rounded max-h-72 overflow-auto">
                {JSON.stringify(result, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
