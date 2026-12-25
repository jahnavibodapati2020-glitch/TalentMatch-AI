
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiFetch, saveSession } from '../lib/api'

function RecruiterAuth() {
  const navigate = useNavigate()

  const [isLogin, setIsLogin] = useState(true)
  const [company, setCompany] = useState('')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setMessage('')

    if (
      !email.trim() ||
      !password ||
      (!isLogin && (!company.trim() || !name.trim()))
    ) {
      setMessage('Please fill in all fields.')
      return
    }

    if (password.length < 8) {
      setMessage('Password must contain at least 8 characters.')
      return
    }

    setLoading(true)

    try {
      const data = await apiFetch(`/${isLogin ? 'login' : 'register'}`, {
        method: 'POST',
        body: JSON.stringify(
          isLogin
            ? { email: email.trim(), password, role: 'Recruiter' }
            : {
                name: name.trim(),
                email: email.trim(),
                password,
                role: 'Recruiter',
                company_name: company.trim()
              }
        )
      })

      if (isLogin) {
        saveSession(data.user, data.token)

        setMessage('Login successful!')

        navigate('/recruiter/dashboard')
      } else {
        setIsLogin(true)
        setPassword('')
        setMessage('Registration successful! Please log in.')
      }

    } catch (error) {
      setMessage(error.message || 'Unable to connect to the server.')
    } finally {
      setLoading(false)
    }
  }

  function switchMode() {
    setIsLogin(!isLogin)
    setCompany('')
    setName('')
    setEmail('')
    setPassword('')
    setMessage('')
  }

  return (
    <div className="auth-container">
      <div className="auth-card">

        <h2>TalentMatch<span> AI</span></h2>

        <h3>
          {isLogin
            ? 'Welcome Back, Recruiter!'
            : 'Create Recruiter Account'}
        </h3>

        <p>
          {isLogin
            ? 'Login to manage your recruitment process.'
            : 'Register to post jobs and discover candidates.'}
        </p>

        <form onSubmit={handleSubmit}>

          {!isLogin && (
            <>
              <input
                type="text"
                placeholder="Company Name"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                required
              />

              <input
                type="text"
                placeholder="Recruiter Name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </>
          )}

          <input
            type="email"
            placeholder="Work Email Address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />

          <input
            type="password"
            placeholder="Password (minimum 8 characters)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            required
          />

          <button
            type="submit"
            className="auth-button"
            disabled={loading}
          >
            {loading
              ? 'Please wait...'
              : isLogin
                ? 'Login'
                : 'Create Account'}
          </button>

        </form>

        {message && (
          <p className="auth-message">{message}</p>
        )}

        <div className="auth-switch">
          {isLogin
            ? "Don't have an account?"
            : 'Already have an account?'}

          <button
            type="button"
            className="switch-button"
            onClick={switchMode}
          >
            {isLogin ? 'Register' : 'Login'}
          </button>
        </div>

      </div>
    </div>
  )
}

export default RecruiterAuth
