
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiFetch, clearSession } from '../lib/api'

const MAX_RESUME_SIZE = 5 * 1024 * 1024

function ApplicantDashboard() {
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [jobs, setJobs] = useState([])
  const [applications, setApplications] = useState([])
  const [selectedJob, setSelectedJob] = useState(null)
  const [resume, setResume] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)

  async function refreshDashboard() {
    const [jobData, applicationData] = await Promise.all([
      apiFetch('/jobs'),
      apiFetch('/applications')
    ])
    setJobs(jobData)
    setApplications(applicationData)
  }

  useEffect(() => {
    let active = true

    Promise.all([apiFetch('/jobs'), apiFetch('/applications')])
      .then(([jobData, applicationData]) => {
        if (!active) return
        setJobs(jobData)
        setApplications(applicationData)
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

  function handleResumeChange(event) {
    const file = event.target.files?.[0]
    setResume(null)
    setMessage('')

    if (!file) return

    if (
      file.type !== 'application/pdf' ||
      !file.name.toLowerCase().endsWith('.pdf')
    ) {
      setMessage('Please upload a PDF file only.')
      event.target.value = ''
      return
    }

    if (file.size > MAX_RESUME_SIZE) {
      setMessage('Resume size must be 5 MB or less.')
      event.target.value = ''
      return
    }

    setResume(file)
  }

  async function handleApplicationSubmit(event) {
    event.preventDefault()

    if (!resume || !selectedJob) {
      setMessage('Please upload your PDF resume.')
      return
    }

    setSubmitting(true)
    setError('')

    const formData = new FormData()
    formData.append('resume', resume)

    try {
      const result = await apiFetch(`/jobs/${selectedJob.id}/apply`, {
        method: 'POST',
        body: formData
      })

      setMessage(result.message || 'Application submitted successfully!')

      try {
        await refreshDashboard()
      } catch (refreshError) {
        setError(
          `Application saved, but the dashboard could not refresh: ${refreshError.message}`
        )
      }
    } catch (requestError) {
      setMessage(requestError.message)
    } finally {
      setSubmitting(false)
    }
  }

  function closeApplication() {
    setSelectedJob(null)
    setResume(null)
    setMessage('')
  }

  const filteredJobs = jobs.filter((job) =>
    `${job.title} ${job.recruiter_name} ${job.location} ${job.skills}`
      .toLowerCase()
      .includes(search.toLowerCase())
  )

  return (
    <div className="dashboard">
      <nav className="dashboard-navbar">
        <h2>TalentMatch<span> AI</span></h2>
        <button onClick={logout}>Logout</button>
      </nav>

      <main className="dashboard-content">
        <h1>Welcome, Applicant!</h1>
        <p>Discover opportunities that match your skills.</p>

        {error && (
          <p className="dashboard-error" role="alert">{error}</p>
        )}

        <input
          className="job-search"
          type="search"
          placeholder="Search jobs, recruiters or skills..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />

        <h2>Available Jobs</h2>

        {loading ? (
          <p>Loading jobs...</p>
        ) : filteredJobs.length > 0 ? (
          <div className="job-list">
            {filteredJobs.map((job) => {
              const application = applications.find(
                (item) => item.job_id === job.id
              )

              return (
                <article className="job-card" key={job.id}>
                  <h3>{job.title}</h3>
                  <p><strong>Recruiter:</strong> {job.recruiter_name}</p>
                  <p><strong>Location:</strong> {job.location}</p>
                  <p><strong>Type:</strong> {job.type}</p>
                  <p><strong>Skills:</strong> {job.skills}</p>
                  <p>{job.description}</p>

                  {application ? (
                    <p className="application-status">
                      Applied · {application.status}
                    </p>
                  ) : (
                    <button
                      onClick={() => {
                        setSelectedJob(job)
                        setMessage('')
                        setResume(null)
                      }}
                    >
                      Apply Now
                    </button>
                  )}
                </article>
              )
            })}
          </div>
        ) : (
          <p>
            {jobs.length
              ? 'No matching jobs found.'
              : 'No jobs are posted yet.'}
          </p>
        )}

        <section className="applications-section">
          <h2>My Applications</h2>

          {loading ? (
            <p>Loading your applications...</p>
          ) : applications.length === 0 ? (
            <p>You have not applied for any jobs yet.</p>
          ) : (
            <div className="job-list">
              {applications.map((application) => (
                <article className="job-card" key={application.id}>
                  <h3>{application.title}</h3>
                  <p>
                    <strong>Recruiter:</strong> {application.recruiter_name}
                  </p>
                  <p>
                    <strong>Applied:</strong>{' '}
                    {new Date(application.applied_at).toLocaleDateString()}
                  </p>
                  <p><strong>Status:</strong> {application.status}</p>
                </article>
              ))}
            </div>
          )}
        </section>
      </main>

      {selectedJob && (
        <div className="application-overlay">
          <div className="application-form">
            <button
              className="close-button"
              type="button"
              onClick={closeApplication}
              aria-label="Close application form"
            >
              ×
            </button>

            <h2>Apply for Job</h2>
            <h3>{selectedJob.title}</h3>
            <p>{selectedJob.recruiter_name}</p>

            <form onSubmit={handleApplicationSubmit}>
              <label htmlFor="resume">
                Upload your resume (PDF, up to 5 MB)
              </label>

              <input
                id="resume"
                type="file"
                accept=".pdf,application/pdf"
                onChange={handleResumeChange}
                required
              />

              {resume && (
                <p className="file-success">
                  Selected: {resume.name}
                </p>
              )}

              {message && (
                <p className="application-message" role="status">
                  {message}
                </p>
              )}

              <button type="submit" disabled={submitting || !resume}>
                {submitting ? 'Submitting...' : 'Submit Application'}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default ApplicantDashboard;