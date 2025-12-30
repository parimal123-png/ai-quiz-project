import { useState } from "react";

function App() {
  const [userCount, setUserCount] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function testBackend() {
    setLoading(true);
    setError("");
    setUserCount(null);

    try {
      const res = await fetch("http://127.0.0.1:8000/db-test");
      if (!res.ok) {
        throw new Error("Backend returned error status");
      }
      const data = await res.json();
      setUserCount(data.user_count);
    } catch (err) {
      console.error(err);
      setError("Could not reach backend. Check if it is running.");
    }

    setLoading(false);
  }

  return (
    <div style={{ padding: "2rem", fontFamily: "sans-serif" }}>
      <h1>AI Quiz Frontend</h1>
      <p>Frontend is working successfully!</p>

      <button
        onClick={testBackend}
        style={{
          padding: "10px 20px",
          background: "black",
          color: "white",
          borderRadius: "8px",
          border: "none",
          cursor: "pointer",
          marginTop: "20px",
        }}
      >
        Test Backend Connection
      </button>

      {loading && <p>Checking backend...</p>}
      {error && <p style={{ color: "red" }}>{error}</p>}
      {userCount !== null && !error && (
        <p style={{ marginTop: "10px" }}>
          User count in database: <b>{userCount}</b>
        </p>
      )}
    </div>
  );
}

export default App;
