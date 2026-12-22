"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import {
  ArrowLeft,
  Users,
  CheckCircle,
  XCircle,
  FileText,
  Download,
  Mail,
  Phone,
  Calendar,
  Sparkles,
  Search,
  UserCheck,
  UserX,
  Clock,
  Eye,
  X,
} from "lucide-react"
import { apiFetch, apiOpenFile } from "@/services/api"
import { useAuthStore } from "@/store/authStore"
import { PageShell } from "@/components/layout/PageShell"
import { Button } from "@/components/ui/Button"
import { toast } from "@/store/toastStore"
import { Avatar } from "@/components/ui/Avatar"

interface Applicant {
  application_id: string
  internship_id: string
  user_id: string
  applicant_name: string
  applicant_email: string
  applicant_phone?: string
  status: string
  applied_at: string
  cover_letter?: string
  skills: string[]
  resume_id?: string
  resume_filename?: string
}

interface ApplicantsResponse {
  total: number
  internship_title: string
  items: Applicant[]
}

export default function EmployerApplicantsPage() {
  const params = useParams()
  const router = useRouter()
  const { user, isAuthenticated, isLoading: authLoading } = useAuthStore()

  const internshipId = params.id as string

  const [title, setTitle] = useState("Internship Applicants")
  const [applicants, setApplicants] = useState<Applicant[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState("")
  const [statusFilter, setStatusFilter] = useState<"all" | "applied" | "shortlisted" | "rejected">("all")

  // Cover Letter / Profile Modal
  const [selectedApplicant, setSelectedApplicant] = useState<Applicant | null>(null)

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push("/login")
      return
    }
    if (user && user.role !== "employer" && !user.is_employer) {
      router.push("/dashboard")
      return
    }
    if (isAuthenticated && internshipId) {
      loadApplicants()
    }
  }, [isAuthenticated, authLoading, user, internshipId])

  const loadApplicants = async () => {
    setLoading(true)
    try {
      const data = await apiFetch<ApplicantsResponse>(
        `/employer/internships/${internshipId}/applicants`
      )
      setTitle(data.internship_title || "Internship Applicants")
      setApplicants(data.items || [])
    } catch (err: any) {
      toast.error("Failed to load applicants", err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleUpdateStatus = async (appId: string, newStatus: "shortlisted" | "rejected" | "applied") => {
    try {
      const updated = await apiFetch<Applicant>(
        `/employer/applications/${appId}/status`,
        {
          method: "PATCH",
          json: { status: newStatus },
        }
      )
      const formattedStatus = newStatus.charAt(0).toUpperCase() + newStatus.slice(1)
      toast.success(
        "Status updated",
        `Application updated to ${formattedStatus}`
      )
      setApplicants((prev) =>
        prev.map((item) =>
          item.application_id === appId ? { ...item, status: newStatus } : item
        )
      )
      if (selectedApplicant && selectedApplicant.application_id === appId) {
        setSelectedApplicant((prev) => (prev ? { ...prev, status: newStatus } : null))
      }
    } catch (err: any) {
      toast.error("Status update failed", err.message)
    }
  }

  const handleViewResume = async (applicant: Applicant) => {
    try {
      if (applicant.resume_id) {
        await apiOpenFile(`/resumes/${applicant.resume_id}/file`)
      } else {
        await apiOpenFile(`/resumes/by-user/${applicant.user_id}`)
      }
    } catch (err: any) {
      toast.error("Resume view failed", err.message || "No resume found for candidate.")
    }
  }

  const filteredApplicants = applicants.filter((item) => {
    const matchesSearch =
      item.applicant_name.toLowerCase().includes(search.toLowerCase()) ||
      item.applicant_email.toLowerCase().includes(search.toLowerCase()) ||
      item.skills.some((s) => s.toLowerCase().includes(search.toLowerCase()))

    const st = item.status.toLowerCase()
    if (statusFilter === "applied") return matchesSearch && (st === "applied" || st === "pending")
    if (statusFilter === "shortlisted") return matchesSearch && st === "shortlisted"
    if (statusFilter === "rejected") return matchesSearch && st === "rejected"
    return matchesSearch
  })

  return (
    <PageShell>
      <div className="space-y-6">
        {/* Back Link & Header */}
        <div>
          <Link
            href="/employer"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-muted-foreground hover:text-primary transition-colors mb-3"
          >
            <ArrowLeft className="h-4 w-4" /> Back to Employer Dashboard
          </Link>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-2xl font-heading font-bold text-foreground">
                Applicants: {title}
              </h1>
              <p className="text-xs text-muted-foreground mt-0.5">
                Review candidate resumes, skill profiles, and manage shortlists.
              </p>
            </div>

            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-xl bg-primary/10 px-3.5 py-1.5 text-xs font-semibold text-primary">
                <Users className="h-4 w-4" /> Total Candidates: {applicants.length}
              </span>
            </div>
          </div>
        </div>

        {/* Filter & Search Bar */}
        <div className="rounded-2xl border border-border bg-card p-4 shadow-card flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
            <input
              type="text"
              placeholder="Search by candidate name, email, or skill..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-xl border border-input bg-background pl-9 pr-3 py-2 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
            />
          </div>

          <div className="flex rounded-xl bg-muted p-1 text-xs">
            <button
              onClick={() => setStatusFilter("all")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                statusFilter === "all"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              All ({applicants.length})
            </button>
            <button
              onClick={() => setStatusFilter("applied")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                statusFilter === "applied"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Applied ({applicants.filter((a) => a.status === "applied" || a.status === "pending").length})
            </button>
            <button
              onClick={() => setStatusFilter("shortlisted")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                statusFilter === "shortlisted"
                  ? "bg-card text-foreground shadow-sm text-emerald-600 font-bold"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Shortlisted ({applicants.filter((a) => a.status === "shortlisted").length})
            </button>
            <button
              onClick={() => setStatusFilter("rejected")}
              className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                statusFilter === "rejected"
                  ? "bg-card text-foreground shadow-sm text-rose-600 font-bold"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Rejected ({applicants.filter((a) => a.status === "rejected").length})
            </button>
          </div>
        </div>

        {/* Applicants List */}
        {loading ? (
          <div className="py-12 text-center text-muted-foreground">
            <div className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-primary border-t-transparent mb-2" />
            <p className="text-sm">Loading applicants list...</p>
          </div>
        ) : filteredApplicants.length === 0 ? (
          <div className="py-12 text-center border-2 border-dashed border-border rounded-2xl p-8 bg-card">
            <Users className="h-10 w-10 text-muted-foreground mx-auto mb-3 opacity-50" />
            <h3 className="text-base font-semibold text-foreground">No Candidates Found</h3>
            <p className="text-xs text-muted-foreground max-w-sm mx-auto mt-1">
              {search
                ? "No candidates match your search filter."
                : "No applications have been submitted for this internship yet."}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4">
            {filteredApplicants.map((item) => {
              const st = item.status.toLowerCase()
              return (
                <div
                  key={item.application_id}
                  className="rounded-2xl border border-border bg-card p-5 transition-all hover:border-primary/40 hover:shadow-card flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between"
                >
                  {/* Info */}
                  <div className="flex items-start gap-4 flex-1">
                    <Avatar name={item.applicant_name} size={44} />

                    <div className="space-y-1.5 flex-1">
                      <div className="flex items-center gap-2.5 flex-wrap">
                        <h3 className="font-heading font-bold text-base text-foreground">
                          {item.applicant_name}
                        </h3>

                        {st === "shortlisted" && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-semibold text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                            <CheckCircle className="h-3 w-3" /> Shortlisted
                          </span>
                        )}
                        {st === "rejected" && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/10 px-2.5 py-0.5 text-xs font-semibold text-rose-600 dark:text-rose-400 border border-rose-500/20">
                            <XCircle className="h-3 w-3" /> Rejected
                          </span>
                        )}
                        {(st === "applied" || st === "pending") && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-blue-500/10 px-2.5 py-0.5 text-xs font-semibold text-blue-600 dark:text-blue-400 border border-blue-500/20">
                            <Clock className="h-3 w-3" /> Applied
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-4 text-xs text-muted-foreground flex-wrap">
                        <span className="flex items-center gap-1">
                          <Mail className="h-3.5 w-3.5" /> {item.applicant_email}
                        </span>
                        {item.applicant_phone && (
                          <span className="flex items-center gap-1">
                            <Phone className="h-3.5 w-3.5" /> {item.applicant_phone}
                          </span>
                        )}
                        {item.applied_at && (
                          <span className="flex items-center gap-1">
                            <Calendar className="h-3.5 w-3.5" /> Applied{" "}
                            {new Date(item.applied_at).toLocaleDateString()}
                          </span>
                        )}
                      </div>

                      {/* Skills Badges */}
                      {item.skills && item.skills.length > 0 && (
                        <div className="flex items-center gap-1.5 flex-wrap pt-1">
                          {item.skills.slice(0, 5).map((skill) => (
                            <span
                              key={skill}
                              className="rounded-lg bg-muted px-2 py-0.5 text-[11px] font-medium text-foreground"
                            >
                              {skill}
                            </span>
                          ))}
                          {item.skills.length > 5 && (
                            <span className="text-[11px] text-muted-foreground">
                              +{item.skills.length - 5} more
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Candidate Actions */}
                  <div className="flex items-center gap-2 border-t border-border pt-3 lg:border-t-0 lg:pt-0 flex-wrap">
                    {/* View Profile / Cover Letter */}
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setSelectedApplicant(item)}
                    >
                      <Eye className="h-4 w-4 mr-1" /> Profile
                    </Button>

                    {/* View Resume */}
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleViewResume(item)}
                      title="View candidate resume PDF/Doc"
                    >
                      <FileText className="h-4 w-4 mr-1 text-primary" /> Resume
                    </Button>

                    {/* Shortlist */}
                    {st !== "shortlisted" && (
                      <Button
                        variant="primary"
                        size="sm"
                        onClick={() => handleUpdateStatus(item.application_id, "shortlisted")}
                        className="bg-emerald-600 hover:bg-emerald-700 text-white"
                      >
                        <UserCheck className="h-4 w-4 mr-1" /> Shortlist
                      </Button>
                    )}

                    {/* Reject */}
                    {st !== "rejected" && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleUpdateStatus(item.application_id, "rejected")}
                        className="text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/20"
                      >
                        <UserX className="h-4 w-4 mr-1" /> Reject
                      </Button>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Candidate Profile / Cover Letter Modal */}
      {selectedApplicant && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-background/80 backdrop-blur-sm animate-fade-in">
          <div className="relative w-full max-w-xl rounded-2xl border border-border bg-surface p-6 shadow-2xl space-y-5">
            <div className="flex items-center justify-between border-b border-border pb-4">
              <div className="flex items-center gap-3">
                <Avatar name={selectedApplicant.applicant_name} size={40} />
                <div>
                  <h2 className="text-lg font-heading font-bold text-foreground">
                    {selectedApplicant.applicant_name}
                  </h2>
                  <p className="text-xs text-muted-foreground">{selectedApplicant.applicant_email}</p>
                </div>
              </div>
              <button
                onClick={() => setSelectedApplicant(null)}
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Candidate Cover Letter */}
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
                Cover Letter / Statement
              </h4>
              <div className="rounded-xl border border-border bg-background p-4 text-sm text-foreground leading-relaxed max-h-48 overflow-y-auto">
                {selectedApplicant.cover_letter ? (
                  selectedApplicant.cover_letter
                ) : (
                  <span className="italic text-muted-foreground">No cover letter submitted by candidate.</span>
                )}
              </div>
            </div>

            {/* Candidate Skills */}
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
                Candidate Extracted Skills
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {selectedApplicant.skills && selectedApplicant.skills.length > 0 ? (
                  selectedApplicant.skills.map((s) => (
                    <span
                      key={s}
                      className="rounded-lg bg-primary/10 border border-primary/20 px-2.5 py-1 text-xs font-medium text-primary"
                    >
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-muted-foreground">No skills parsed yet.</span>
                )}
              </div>
            </div>

            {/* Modal Actions */}
            <div className="flex items-center justify-between border-t border-border pt-4">
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleViewResume(selectedApplicant)}
              >
                <FileText className="h-4 w-4 mr-1 text-primary" /> Open Resume
              </Button>

              <div className="flex items-center gap-2">
                {selectedApplicant.status !== "shortlisted" && (
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => handleUpdateStatus(selectedApplicant.application_id, "shortlisted")}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white"
                  >
                    <UserCheck className="h-4 w-4 mr-1" /> Shortlist Candidate
                  </Button>
                )}
                {selectedApplicant.status !== "rejected" && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleUpdateStatus(selectedApplicant.application_id, "rejected")}
                    className="text-rose-600"
                  >
                    <UserX className="h-4 w-4 mr-1" /> Reject Candidate
                  </Button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </PageShell>
  )
}
