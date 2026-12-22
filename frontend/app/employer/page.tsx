"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import {
  Briefcase,
  Users,
  CheckCircle,
  Plus,
  Search,
  Edit,
  Trash2,
  Lock,
  Eye,
  Building,
  MapPin,
  Clock,
  Sparkles,
  AlertCircle,
} from "lucide-react"
import { apiFetch } from "@/services/api"
import { useAuthStore } from "@/store/authStore"
import { PageShell } from "@/components/layout/PageShell"
import { Button } from "@/components/ui/Button"
import { toast } from "@/store/toastStore"
import { PostInternshipModal } from "@/components/employer/PostInternshipModal"

interface Stats {
  total_internships: number
  active_postings: number
  total_applicants: number
}

interface EmployerInternship {
  id: string
  title: string
  company: string
  description: string
  location?: string
  is_remote: boolean
  duration_weeks?: number
  stipend_amount?: number
  stipend_currency: string
  sector?: string
  is_active: boolean
  applicant_count: number
  created_at: string
}

export default function EmployerDashboardPage() {
  const router = useRouter()
  const { user, isAuthenticated, isLoading: authLoading } = useAuthStore()

  const [stats, setStats] = useState<Stats>({
    total_internships: 0,
    active_postings: 0,
    total_applicants: 0,
  })
  const [internships, setInternships] = useState<EmployerInternship[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState("")
  const [filterTab, setFilterTab] = useState<"all" | "active" | "closed">("all")

  // Modal State
  const [modalOpen, setModalOpen] = useState(false)
  const [editingInternship, setEditingInternship] = useState<EmployerInternship | null>(null)

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push("/login")
      return
    }
    if (user && user.role !== "employer" && !user.is_employer) {
      router.push("/dashboard")
      return
    }
    if (isAuthenticated) {
      loadData()
    }
  }, [isAuthenticated, authLoading, user])

  const loadData = async () => {
    setLoading(true)
    try {
      const [statsRes, listRes] = await Promise.all([
        apiFetch<Stats>("/employer/stats"),
        apiFetch<{ items: EmployerInternship[] }>("/employer/internships"),
      ])
      setStats(statsRes)
      setInternships(listRes.items || [])
    } catch (err: any) {
      toast.error("Error loading dashboard data", err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleOpenCreateModal = () => {
    setEditingInternship(null)
    setModalOpen(true)
  }

  const handleOpenEditModal = (item: EmployerInternship) => {
    setEditingInternship(item)
    setModalOpen(true)
  }

  const handleCloseInternship = async (id: string, title: string) => {
    if (!confirm(`Are you sure you want to close "${title}"? New candidates will not be able to apply.`)) {
      return
    }
    try {
      await apiFetch(`/employer/internships/${id}/close`, { method: "POST" })
      toast.success("Internship closed", `"${title}" has been closed.`)
      loadData()
    } catch (err: any) {
      toast.error("Action failed", err.message)
    }
  }

  const handleDeleteInternship = async (id: string, title: string) => {
    if (!confirm(`Are you sure you want to permanently delete "${title}"?`)) {
      return
    }
    try {
      await apiFetch(`/employer/internships/${id}`, { method: "DELETE" })
      toast.success("Internship deleted", `"${title}" has been removed.`)
      loadData()
    } catch (err: any) {
      toast.error("Delete failed", err.message)
    }
  }

  const filteredInternships = internships.filter((item) => {
    const matchesSearch =
      item.title.toLowerCase().includes(search.toLowerCase()) ||
      item.company.toLowerCase().includes(search.toLowerCase()) ||
      (item.location || "").toLowerCase().includes(search.toLowerCase())

    if (filterTab === "active") return matchesSearch && item.is_active
    if (filterTab === "closed") return matchesSearch && !item.is_active
    return matchesSearch
  })

  return (
    <PageShell>
      <div className="space-y-8">
        {/* Header Bar */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/10 px-3 py-1 text-xs font-semibold text-primary mb-2">
              <Building className="h-3.5 w-3.5" /> Employer / Recruiter Portal
            </div>
            <h1 className="text-3xl font-heading font-bold text-foreground">
              Welcome, {user?.full_name || "Employer"}
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              Manage your internship postings, review candidate applications, and shortlist talent.
            </p>
          </div>

          <Button variant="primary" size="lg" onClick={handleOpenCreateModal} className="shadow-md">
            <Plus className="h-5 w-5 mr-1.5" /> Post New Internship
          </Button>
        </div>

        {/* Summary Metrics */}
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
          <div className="rounded-2xl border border-border bg-card p-6 shadow-card flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Total Internships
              </p>
              <h3 className="text-3xl font-bold font-heading text-foreground mt-2">
                {stats.total_internships}
              </h3>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
              <Briefcase className="h-6 w-6" />
            </div>
          </div>

          <div className="rounded-2xl border border-border bg-card p-6 shadow-card flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Active Postings
              </p>
              <h3 className="text-3xl font-bold font-heading text-emerald-600 dark:text-emerald-400 mt-2">
                {stats.active_postings}
              </h3>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-500/10 text-emerald-500">
              <CheckCircle className="h-6 w-6" />
            </div>
          </div>

          <div className="rounded-2xl border border-border bg-card p-6 shadow-card flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Total Applicants
              </p>
              <h3 className="text-3xl font-bold font-heading text-primary mt-2">
                {stats.total_applicants}
              </h3>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-500/10 text-blue-500">
              <Users className="h-6 w-6" />
            </div>
          </div>
        </div>

        {/* My Internships Section */}
        <div className="rounded-2xl border border-border bg-card p-6 shadow-card space-y-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-border pb-4">
            <div>
              <h2 className="text-xl font-heading font-bold text-foreground">My Internships</h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                Overview of listings created by your account
              </p>
            </div>

            {/* Filter Tabs & Search */}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <div className="relative">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <input
                  type="text"
                  placeholder="Search listings..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="rounded-xl border border-input bg-background pl-9 pr-3 py-1.5 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 w-full sm:w-48"
                />
              </div>

              <div className="flex rounded-xl bg-muted p-1 text-xs">
                <button
                  onClick={() => setFilterTab("all")}
                  className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                    filterTab === "all"
                      ? "bg-surface text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  All ({internships.length})
                </button>
                <button
                  onClick={() => setFilterTab("active")}
                  className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                    filterTab === "active"
                      ? "bg-surface text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  Active ({internships.filter((i) => i.is_active).length})
                </button>
                <button
                  onClick={() => setFilterTab("closed")}
                  className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                    filterTab === "closed"
                      ? "bg-surface text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  Closed ({internships.filter((i) => !i.is_active).length})
                </button>
              </div>
            </div>
          </div>

          {/* Table / List */}
          {loading ? (
            <div className="py-12 text-center text-muted-foreground">
              <div className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-primary border-t-transparent mb-2" />
              <p className="text-sm">Loading your internships...</p>
            </div>
          ) : filteredInternships.length === 0 ? (
            <div className="py-12 text-center border-2 border-dashed border-border rounded-2xl p-8">
              <Briefcase className="h-10 w-10 text-muted-foreground mx-auto mb-3 opacity-50" />
              <h3 className="text-base font-semibold text-foreground">No Internships Found</h3>
              <p className="text-xs text-muted-foreground max-w-sm mx-auto mt-1 mb-4">
                {search
                  ? "No listings match your search criteria."
                  : "You haven't posted any internships yet. Click below to create your first listing."}
              </p>
              {!search && (
                <Button variant="primary" size="sm" onClick={handleOpenCreateModal}>
                  <Plus className="h-4 w-4 mr-1" /> Post Internship
                </Button>
              )}
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4">
              {filteredInternships.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5 transition-all hover:border-primary/40 hover:shadow-soft md:flex-row md:items-center md:justify-between"
                >
                  <div className="space-y-1.5 flex-1">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <h3 className="font-heading font-bold text-lg text-foreground hover:text-primary">
                        {item.title}
                      </h3>
                      {item.is_active ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2.5 py-0.5 text-xs font-semibold text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                          <CheckCircle className="h-3 w-3" /> Active
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2.5 py-0.5 text-xs font-semibold text-muted-foreground border border-border">
                          <Lock className="h-3 w-3" /> Closed
                        </span>
                      )}
                      {item.sector && (
                        <span className="rounded-full bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary">
                          {item.sector}
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-4 text-xs text-muted-foreground flex-wrap">
                      <span className="flex items-center gap-1">
                        <Building className="h-3.5 w-3.5" /> {item.company}
                      </span>
                      <span className="flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5" /> {item.location || "N/A"}{" "}
                        {item.is_remote ? "(Remote)" : ""}
                      </span>
                      {item.stipend_amount ? (
                        <span>
                          ₹{item.stipend_amount.toLocaleString()}/mo
                        </span>
                      ) : null}
                      {item.duration_weeks ? (
                        <span className="flex items-center gap-1">
                          <Clock className="h-3.5 w-3.5" /> {item.duration_weeks} wks
                        </span>
                      ) : null}
                    </div>
                  </div>

                  {/* Actions & Applicant Pill */}
                  <div className="flex items-center gap-3 border-t border-border pt-3 md:border-t-0 md:pt-0">
                    <Link
                      href={`/employer/internships/${item.id}/applicants`}
                      className="inline-flex items-center gap-2 rounded-xl bg-accent px-3.5 py-2 text-xs font-semibold text-primary transition-colors hover:bg-accent/80"
                    >
                      <Users className="h-4 w-4" />
                      <span>Applicants</span>
                      <span className="ml-1 rounded-full bg-primary px-2 py-0.5 text-[10px] font-bold text-primary-foreground">
                        {item.applicant_count}
                      </span>
                    </Link>

                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleOpenEditModal(item)}
                      title="Edit internship"
                    >
                      <Edit className="h-4 w-4" />
                    </Button>

                    {item.is_active ? (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleCloseInternship(item.id, item.title)}
                        title="Close internship"
                        className="text-amber-600 hover:text-amber-700"
                      >
                        <Lock className="h-4 w-4" />
                      </Button>
                    ) : null}

                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleDeleteInternship(item.id, item.title)}
                      title="Delete internship"
                      className="text-destructive hover:bg-destructive/10"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Create / Edit Modal */}
      <PostInternshipModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onSuccess={loadData}
        initialData={editingInternship}
      />
    </PageShell>
  )
}
