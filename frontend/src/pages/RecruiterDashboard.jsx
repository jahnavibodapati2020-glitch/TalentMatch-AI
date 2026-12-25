
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiFetch, clearSession, downloadFile } from '../lib/api'

const emptyForm = {
  title: '',
  location: '',
  type: 'Full-time',
  skills: '',
  description: ''
}

function formatScore(value) {
  return value == null ? 'Not available' : `${Number(value).toFixed(2)}%`
}

function RecruiterDashboard() {
  const navigate = useNavigate()
  const [jobs, setJobs] = useState([])
  const [analytics, setAnalytics] = useState(null)
  const [applicants, setApplicants] = useState([])
  const [selectedJob, setSelectedJob] = useState(null)
  const [formData, setFormData] = useState(emptyForm)
  const [editingJobId, setEditingJobId] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function refreshDashboard() {
    const [jobData, analyticsData] = await Promise.all([
      apiFetch('/jobs'),
      apiFetch('/analytics')
    ])
    setJobs(jobData)
    setAnalytics(analyticsData)
  }

  useEffect(() => {
    let active = true
    Promise.all([apiFetch('/jobs'), apiFetch('/analytics')])
      .then(([jobData, analyticsData]) => {
        if (!active) return
        setJobs(jobData)
        setAnalytics(analyticsData)
      })
      .catch((requestError) => {
        if (active) setError(requestError.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  function logout() {
    clearSession()
    navigate('/')
  }

  function openNewJobForm() {
    setEditingJobId(null)
    setFormData(emptyForm)
    setShowForm(true)
  }

  function handleEdit(job) {
    setEditingJobId(job.id)
    setFormData({
      title: job.title,
      location: job.location,
      type: job.type,
      skills: job.skills,
      description: job.description
    })
    setShowForm(true)
  }

  function handleChange(event) {
    setFormData((current) => ({
      ...current,
      [event.target.name]: event.target.value
    }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')

    try {
      await apiFetch(
        editingJobId ? `/jobs/${editingJobId}` : '/jobs',
        {
          method: editingJobId ? 'PUT' : 'POST',
          body: JSON.stringify(formData)
        }
      )
      setShowForm(false)
      setEditingJobId(null)
      setFormData(emptyForm)
      await refreshDashboard()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(job) {
    if (!window.confirm(`Delete the "${job.title}" job posting?`)) return
    setError('')

    try {
      await apiFetch(`/jobs/${job.id}`, { method: 'DELETE' })
      if (selectedJob?.id === job.id) {
        setSelectedJob(null)
        setApplicants([])
      }
      await refreshDashboard()
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  async function showApplicants(job) {
    setSelectedJob(job)
    setApplicants([])
    setError('')

    try {
      setApplicants(await apiFetch(`/jobs/${job.id}/applications`))
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  async function updateApplicantStatus(applicationId, status) {
    setError('')
    try {
      await apiFetch(`/applications/${applicationId}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status })
      })
      setApplicants((current) => current.map((applicant) => (
        applicant.id === applicationId
          ? { ...applicant, status }
          : applicant
      )))
      await refreshDashboard()
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  async function handleResumeDownload(applicant) {
    setError('')
    try {
      await downloadFile(
        `/applications/${applicant.id}/resume`,
        applicant.resume || 'resume.pdf'
      )
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  const totalApplicants = jobs.reduce(
    (total, job) => total + Number(job.applicants || 0),
    0
  )

  const maxJobApplicants = Math.max(
    1,
    ...(analytics?.jobs || []).map((job) => Number(job.applicants || 0))
  )

  return (
    <div className="dashboard">
      <nav className="dashboard-navbar">
        <h2>TalentMatch<span> AI</span></h2>
        <button onClick={logout}>Logout</button>
      </nav>

      <main className="dashboard-content">
        <h1>Welcome, Recruiter!</h1>
        <p>Manage your job openings and discover talented candidates.</p>

        {error && <p className="dashboard-error" role="alert">{error}</p>}

        <div className="recruiter-stats">
          <div className="stat-card">
            <h2>{analytics?.total_jobs ?? jobs.length}</h2>
            <p>Active Jobs</p>
          </div>
          <div className="stat-card">
            <h2>{analytics?.total_applicants ?? totalApplicants}</h2>
            <p>Total Applicants</p>
          </div>
        </div>

        {analytics && (
          <section className="analytics-panel">
            <h2>Recruitment Analytics</h2>
            <div className="analytics-statuses">
              {Object.entries(analytics.statuses).map(([status, count]) => (
                <div className="analytics-status" key={status}>
                  <span>{status}</span>
                  <strong>{count}</strong>
                </div>
              ))}
            </div>

            <h3>Applicants by job</h3>
            {analytics.jobs.length === 0 ? (
              <p>Post a job to start seeing applicant analytics.</p>
            ) : (
              <div className="analytics-jobs">
                {analytics.jobs.map((job) => (
                  <div className="analytics-job" key={job.id}>
                    <div className="analytics-job-label">
                      <span>{job.title}</span>
                      <span>{job.applicants} applicants</span>
                    </div>
                    <div className="analytics-bar-track">
                      <div
                        className="analytics-bar"
                        style={{
                          width: `${Number(job.applicants || 0) === 0
                            ? 0
                            : Math.max(
                              4,
                              Number(job.applicants) / maxJobApplicants * 100
                            )}%`
                        }}
                      />
                    </div>
                    <small>
                      Average match: {Number(job.average_match || 0).toFixed(0)}%
                    </small>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        <div className="recruiter-heading">
          <h2>Your Job Postings</h2>
          <button onClick={openNewJobForm}>+ Post a Job</button>
        </div>

        {showForm && (
          <div className="job-form-container">
            <div className="job-form-header">
              <h2>{editingJobId ? 'Edit Job Posting' : 'Create a Job Posting'}</h2>
              <p>Enter the details to publish a new opportunity.</p>
            </div>

            <form className="job-form" onSubmit={handleSubmit}>
              <div className="form-field">
                <label htmlFor="job-title">Job Title</label>
                <input
                  id="job-title"
                  name="title"
                  value={formData.title}
                  onChange={handleChange}
                  maxLength={150}
                  required
                />
              </div>

              <div className="form-field">
                <label htmlFor="job-location">Location</label>
                <input
                  id="job-location"
                  name="location"
                  value={formData.location}
                  onChange={handleChange}
                  maxLength={100}
                  required
                />
              </div>

              <div className="form-field">
                <label htmlFor="job-type">Employment Type</label>
                <select
                  id="job-type"
                  name="type"
                  value={formData.type}
                  onChange={handleChange}
                >
                  <option>Full-time</option>
                  <option>Part-time</option>
                  <option>Internship</option>
                  <option>Contract</option>
                  <option>Remote</option>
                </select>
              </div>

              <div className="form-field">
                <label htmlFor="job-skills">Required Skills</label>
                <input
                  id="job-skills"
                  name="skills"
                  value={formData.skills}
                  onChange={handleChange}
                  maxLength={10000}
                  required
                />
              </div>

              <div className="form-field full-width">
                <label htmlFor="job-description">Job Description</label>
                <textarea
                  id="job-description"
                  name="description"
                  value={formData.description}
                  onChange={handleChange}
                  maxLength={20000}
                  required
                />
              </div>

              <div className="job-form-actions full-width">
                <button className="publish-btn" type="submit" disabled={saving}>
                  {saving ? 'Saving...' : editingJobId ? 'Update Job' : 'Publish Job'}
                </button>
                <button
                  className="cancel-btn"
                  type="button"
                  onClick={() => {
                    setShowForm(false)
                    setEditingJobId(null)
                    setFormData(emptyForm)
                  }}
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        )}

        {loading ? (
          <p>Loading job postings...</p>
        ) : jobs.length === 0 ? (
          <p>No job postings yet. Post your first opportunity above.</p>
        ) : (
          <div className="job-list">
            {jobs.map((job) => (
              <div className="job-card" key={job.id}>
                <h3>{job.title}</h3>
                <p><strong>Location:</strong> {job.location}</p>
                <p><strong>Type:</strong> {job.type}</p>
                <p><strong>Required Skills:</strong> {job.skills}</p>
                <p><strong>Applicants:</strong> {job.applicants}</p>

                <div className="job-card-actions">
                  <button onClick={() => showApplicants(job)}>
                    View Applicants
                  </button>
                  <button onClick={() => handleEdit(job)}>Edit Job</button>
                  <button
                    className="delete-job-btn"
                    onClick={() => handleDelete(job)}
                  >
                    Delete Job
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {selectedJob && (
          <section className="applicants-section">
            <div className="applicants-header">
              <div>
                <h2>Applicants</h2>
                <p>Applications for {selectedJob.title}</p>
              </div>
              <button onClick={() => setSelectedJob(null)}>Close</button>
            </div>

            {applicants.length === 0 ? (
              <p>No applicants for this job yet.</p>
            ) : (
              <div className="applicant-list">
                {applicants.map((applicant) => (
                  <article className="applicant-card" key={applicant.id}>
                    <h3>{applicant.name}</h3>
                    <p>{applicant.email}</p>
                    <p><strong>Resume:</strong> {applicant.resume}</p>

                    <button
                      className="resume-download-btn"
                      onClick={() => handleResumeDownload(applicant)}
                    >
                      Download Resume
                    </button>

                    <div className="match-score">
                      Skill Match Score: {formatScore(applicant.score)}
                    </div>

                    <p><strong>Status:</strong> {applicant.status}</p>
                    <p><strong>Matched Skills:</strong> {applicant.matched || 'None'}</p>
                    <p><strong>Missing Skills:</strong> {applicant.missing || 'None'}</p>

                    <div className="match-analysis">
                      <h4>AI Match Analysis</h4>

                      <p>
                        <strong>TF-IDF Similarity:</strong>{' '}
                        {formatScore(applicant.tfidf_score)}
                      </p>

                      <p>
                        <strong>Semantic Similarity:</strong>{' '}
                        {formatScore(applicant.semantic_score)}
                      </p>

                      <p>
                        <strong>Skill Coverage:</strong>{' '}
                        {formatScore(applicant.skill_coverage)}
                      </p>

                      <div className="match-explanation">
                        <strong>AI Match Explanation</strong>
                        <p>
                          {applicant.explanation ||
                            'Explanation is not available for this application.'}
                        </p>
                      </div>

                      <small>
                        These scores indicate textual similarity and skill
                        coverage. They are decision-support signals, not a
                        measure of a candidate's overall ability.
                      </small>
                    </div>

                    <div className="applicant-actions">
                      <button
                        onClick={() => updateApplicantStatus(applicant.id, 'Shortlisted')}
                        disabled={applicant.status === 'Shortlisted'}
                      >
                        Shortlist
                      </button>
                      <button
                        onClick={() => updateApplicantStatus(applicant.id, 'Rejected')}
                        disabled={applicant.status === 'Rejected'}
                      >
                        Reject
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  )
}

export default RecruiterDashboard
