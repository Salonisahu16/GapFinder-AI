import { useState } from "react";
import axios from "axios";
import "./App.css";

const API = "https://gapfinder-ai-mmum.onrender.com";

function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [email, setEmail] = useState("student@demo.com");
  const [password, setPassword] = useState("demo123");
  const [message, setMessage] = useState("");
  const [result, setResult] = useState(null);
  const [file, setFile] = useState(null);
  const [question, setQuestion] = useState("");
  const [topic, setTopic] = useState("DBMS");
  const [quiz, setQuiz] = useState(null);
  const [answers, setAnswers] = useState({});

  const headers = { Authorization: `Bearer ${token}` };

  const login = async () => {
    try {
      const res = await axios.post(`${API}/auth/login`, {
        email,
        password,
      });
      const accessToken = res.data.access_token;
      setToken(accessToken);
      localStorage.setItem("token", accessToken);
      setMessage("Login successful!");
    } catch (e) {
      setMessage(JSON.stringify(e.response?.data || e.message));
    }
  };

  const upload = async () => {
    if (!file) return setMessage("Please select a file");
    try {
      const data = new FormData();
      data.append("file", file);
      data.append("doc_type", "study_material");

      const res = await axios.post(`${API}/documents/upload`, data, {
        headers: { ...headers, "Content-Type": "multipart/form-data" },
      });
      setResult(res.data);
      setMessage("Document uploaded successfully!");
    } catch (e) {
      setMessage(JSON.stringify(e.response?.data || e.message));
    }
  };

  const askAI = async () => {
    if (!question.trim()) {
      setMessage("Please enter your question first.");
      return;
    }

    try {
      setMessage("AI is thinking...");

      const res = await axios.post(
        `${API}/ai/ask`,
        { question: question },
        { headers }
      );

      setResult(res.data);
      setMessage("AI response received successfully!");
    } catch (e) {
      console.log("AI ERROR:", e.response?.data || e.message);
      setMessage(
        "Error: " + JSON.stringify(e.response?.data || e.message)
      );
    }
  };

  const generateQuiz = async () => {
    try {
      const res = await axios.post(
        `${API}/quiz/generate`,
        { topic, num_questions: 5 },
        { headers }
      );

      setQuiz(res.data);
      setAnswers({});
      setResult(null);
      setMessage("Quiz generated successfully!");
    } catch (e) {
      setMessage(JSON.stringify(e.response?.data || e.message));
    }
  };

  const submitQuiz = async () => {
    try {
      if (Object.keys(answers).length !== quiz.questions.length) {
        setMessage("Please answer all questions first!");
        return;
      }

      const res = await axios.post(
        `${API}/quiz/submit`,
        {
          quiz_id: quiz.quiz_id,
          answers: answers
        },
        { headers }
      );

      setResult(res.data);
      setMessage("Quiz submitted successfully!");
      setQuiz(null);
    } catch (e) {
      setMessage(JSON.stringify(e.response?.data || e.message));
    }
  };

  const revision = async () => {
    try {
      const res = await axios.post(
        `${API}/revision/plan`,
        { days_left: 7, hours_per_day: 2 },
        { headers }
      );
      setResult(res.data);
    } catch (e) {
      setMessage(JSON.stringify(e.response?.data || e.message));
    }
  };

  const progress = async () => {
    try {
      const res = await axios.get(`${API}/progress`, { headers });
      setResult(res.data);
    } catch (e) {
      setMessage(JSON.stringify(e.response?.data || e.message));
    }
  };

  const logout = () => {
    setToken("");
    localStorage.removeItem("token");
    setResult(null);
    setMessage("Logged out");
  };

  return (
    <div className="app">
      <header>
        <h1>🎓 GapFinder AI</h1>
        <p>Your AI-powered Diagnostic Study Assistant</p>
        {token && <button onClick={logout}>Logout</button>}
      </header>

      {!token ? (
        <div className="card login">
          <h2>Student Login</h2>
          <input value={email} onChange={e => setEmail(e.target.value)} placeholder="Email" />
          <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Password" />
          <button onClick={login}>Login</button>
          <p>Demo: student@demo.com / demo123</p>
        </div>
      ) : (
        <>
          <h2>Welcome, Student! 👋</h2>
          <div className="grid">
            <div className="card">
              <h3>📁 Upload Documents</h3>
              <input type="file" accept=".pdf,.txt" onChange={e => setFile(e.target.files[0])} />
              <button onClick={upload}>Upload Document</button>
            </div>

            <div className="card">
              <h3>🤖 AI Study Assistant</h3>
              <textarea value={question} onChange={e => setQuestion(e.target.value)} placeholder="Ask a question about your study material..." />
              <button onClick={askAI}>Ask AI</button>
            </div>

            <div className="card">
              <h3>📝 Diagnostic Quiz</h3>
              <input value={topic} onChange={e => setTopic(e.target.value)} placeholder="Enter topic" />
              <button onClick={generateQuiz}>Generate Quiz</button>
            </div>

            <div className="card">
              <h3>📅 Revision Planner</h3>
              <p>Generate your personalized 7-day revision plan.</p>
              <button onClick={revision}>Generate Plan</button>
            </div>

            <div className="card">
              <h3>📊 Progress Tracking</h3>
              <p>View your quiz attempts and performance.</p>
              <button onClick={progress}>View Progress</button>
            </div>
          </div>
        </>
      )}
      {quiz && (
        <div className="card output">
          <h2>Diagnostic Quiz</h2>

          {quiz.questions.map((q) => (
            <div key={q.id} className="question-box">
              <h3>{q.id}. {q.question}</h3>

              {Object.entries(q.options).map(([key, value]) => (
                <label key={key} className="option">
                  <input
                    type="radio"
                    name={`question-${q.id}`}
                    value={key}
                    checked={answers[q.id] === key}
                    onChange={() =>
                      setAnswers({ ...answers, [q.id]: key })
                    }
                  />
                  {key}. {value}
                </label>
              ))}
            </div>
          ))}

          <button onClick={submitQuiz}>Submit Quiz</button>
        </div>
      )}

      {message && <p className="message">{message}</p>}

      {result && (
        <div className="card output">
          <h2>Results</h2>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

export default App;