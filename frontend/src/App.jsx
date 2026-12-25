
import {
  BrowserRouter,
  Navigate,
  Routes,
  Route,
  useNavigate
} from 'react-router-dom'
import ApplicantAuth from './pages/ApplicantAuth'
import RecruiterAuth from './pages/RecruiterAuth'
import ApplicantDashboard from './pages/ApplicantDashboard'
import './App.css'
import RecruiterDashboard from './pages/RecruiterDashboard'
import { getSession } from './lib/api'

function ProtectedRoute({ role, children }) {
  const session = getSession()
  if (!session) {
    return <Navigate to={role === 'Applicant' ? '/applicant' : '/recruiter'} replace />
  }
  if (session.user.role !== role) {
    return (
      <Navigate
        to={session.user.role === 'Applicant'
          ? '/applicant/dashboard'
          : '/recruiter/dashboard'}
        replace
      />
    )
  }
  return children
}

function Home() {
  const navigate = useNavigate()

  return (
    <div className="app">
      <nav className="navbar">
        <h2 className="brand">
          TalentMatch<span> AI</span>
        </h2>

        <div className="nav-links">
          <a href="#home">Home</a>
          <a href="#about">About</a>
          <a href="#roles">Get Started</a>
        </div>
      </nav>

      <main id="home">
        <section className="hero-section">
          <p className="tagline">SMARTER HIRING STARTS HERE</p>

          <h1>
            Find the right talent.
            <br />
            <span>Build the future.</span>
          </h1>

          <p className="description">
            An AI-powered recruitment platform that connects
            talented people with the right opportunities.
          </p>

          <a href="#roles" className="main-button">
            Get Started →
          </a>
        </section>

        <section id="roles" className="roles-section">
          <h2>How would you like to continue?</h2>
          <p>Select your account type to get started.</p>

          <div className="role-cards">
            <div className="role-card">
              <div className="role-icon">👩‍💻</div>
              <h3>I'm an Applicant</h3>

              <p>
                Discover job opportunities, upload your resume
                and track your applications.
              </p>

              <button onClick={() => navigate('/applicant')}>
                Continue as Applicant →
              </button>
            </div>

            <div className="role-card">
              <div className="role-icon">💼</div>
              <h3>I'm a Recruiter</h3>

              <p>
                Post jobs, discover qualified candidates and
                manage your recruitment process.
              </p>

              <button onClick={() => navigate('/recruiter')}>
                Continue as Recruiter →
              </button>
            </div>
          </div>
        </section>
      </main>

      <footer id="about">
        <h3>TalentMatch AI</h3>
        <p>Connecting talent with opportunity through AI.</p>
        <p>© 2026 TalentMatch AI. All rights reserved.</p>
      </footer>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/applicant" element={<ApplicantAuth />} />
        <Route path="/recruiter" element={<RecruiterAuth />} />
        <Route
          path="/applicant/dashboard"
          element={
            <ProtectedRoute role="Applicant">
              <ApplicantDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/recruiter/dashboard"
          element={
            <ProtectedRoute role="Recruiter">
              <RecruiterDashboard />
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  )
}

export default App
