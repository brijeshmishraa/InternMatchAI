"use client"

import { useEffect, useState } from "react"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import * as z from "zod"
import { X, Briefcase, MapPin, Building, DollarSign, Calendar, AlertCircle, CheckCircle2, Award, Users } from "lucide-react"
import { apiFetch } from "@/services/api"
import { Input, Label, FieldError } from "@/components/ui/Input"
import { Button } from "@/components/ui/Button"
import { toast } from "@/store/toastStore"

const internshipSchema = z.object({
  title: z.string().min(3, { message: "Title must be at least 3 characters" }),
  company: z.string().min(2, { message: "Company name is required" }),
  description: z.string().min(10, { message: "Description must be at least 10 characters" }),
  location: z.string().optional(),
  is_remote: z.boolean().default(false),
  duration_weeks: z.coerce.number().min(1, { message: "Duration must be at least 1 week" }),
  stipend_amount: z.coerce.number().min(0, { message: "Stipend cannot be negative" }),
  stipend_currency: z.string().default("INR"),
  sector: z.string().min(2, { message: "Sector is required" }),
  min_gpa: z.coerce.number().min(0).max(10).optional(),
  required_degree: z.string().optional(),
  total_seats: z.coerce.number().min(1, { message: "Must have at least 1 seat" }),
})

export type InternshipFormValues = z.infer<typeof internshipSchema>

interface PostInternshipModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
  initialData?: any | null
}

const SECTORS = [
  "Technology",
  "Public Policy",
  "Finance",
  "Data Science",
  "Cybersecurity",
  "Education",
  "Commerce",
  "Health Tech",
  "Sustainability",
  "Social Development",
]

const DEGREES = [
  "Bachelor of Technology",
  "Master of Technology",
  "Master of Computer Applications",
  "Bachelor of Science",
  "Master of Business Administration",
  "Any Degree",
]

export function PostInternshipModal({
  isOpen,
  onClose,
  onSuccess,
  initialData,
}: PostInternshipModalProps) {
  const [serverError, setServerError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const isEditing = !!initialData?.id

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<InternshipFormValues>({
    resolver: zodResolver(internshipSchema),
    defaultValues: {
      title: "",
      company: "",
      description: "",
      location: "Bengaluru",
      is_remote: false,
      duration_weeks: 12,
      stipend_amount: 20000,
      stipend_currency: "INR",
      sector: "Technology",
      min_gpa: 7.0,
      required_degree: "Bachelor of Technology",
      total_seats: 5,
    },
  })

  useEffect(() => {
    if (initialData) {
      reset({
        title: initialData.title || "",
        company: initialData.company || "",
        description: initialData.description || "",
        location: initialData.location || "",
        is_remote: !!initialData.is_remote,
        duration_weeks: initialData.duration_weeks || 12,
        stipend_amount: initialData.stipend_amount || 0,
        stipend_currency: initialData.stipend_currency || "INR",
        sector: initialData.sector || "Technology",
        min_gpa: initialData.min_gpa ? Number(initialData.min_gpa) : 7.0,
        required_degree: initialData.required_degree || "Bachelor of Technology",
        total_seats: initialData.total_seats || 5,
      })
    } else {
      reset({
        title: "",
        company: "",
        description: "",
        location: "Bengaluru",
        is_remote: false,
        duration_weeks: 12,
        stipend_amount: 20000,
        stipend_currency: "INR",
        sector: "Technology",
        min_gpa: 7.0,
        required_degree: "Bachelor of Technology",
        total_seats: 5,
      })
    }
  }, [initialData, reset])

  if (!isOpen) return null

  const onSubmit = async (data: InternshipFormValues) => {
    setServerError(null)
    setIsSubmitting(true)
    try {
      if (isEditing) {
        await apiFetch(`/employer/internships/${initialData.id}`, {
          method: "PATCH",
          json: data,
        })
        toast.success("Internship updated", `${data.title} has been updated.`)
      } else {
        await apiFetch("/employer/internships", {
          method: "POST",
          json: data,
        })
        toast.success("Internship posted", `${data.title} is now active!`)
      }
      onSuccess()
      onClose()
    } catch (err: any) {
      setServerError(err.message || "Failed to save internship. Please try again.")
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-background/80 backdrop-blur-sm animate-fade-in overflow-y-auto">
      <div className="relative w-full max-w-2xl rounded-2xl border border-border bg-surface shadow-2xl p-6 my-8 max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-border pb-4 mb-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
              <Briefcase className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-xl font-heading font-bold text-foreground">
                {isEditing ? "Edit Internship Listing" : "Post New Internship"}
              </h2>
              <p className="text-xs text-muted-foreground">
                {isEditing ? "Update position details for candidates" : "Create an opportunity for candidates on InternMatch AI"}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Error Notification */}
        {serverError && (
          <div className="mb-5 flex items-start gap-2.5 rounded-xl border border-destructive/20 bg-destructive/10 p-3.5 text-sm text-destructive">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{serverError}</span>
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="title">Internship Title *</Label>
              <Input
                id="title"
                icon={Briefcase}
                placeholder="e.g. Software Engineer Intern"
                error={!!errors.title}
                {...register("title")}
              />
              <FieldError>{errors.title?.message}</FieldError>
            </div>

            <div>
              <Label htmlFor="company">Company / Organization *</Label>
              <Input
                id="company"
                icon={Building}
                placeholder="e.g. Tech Solutions Pvt Ltd"
                error={!!errors.company}
                {...register("company")}
              />
              <FieldError>{errors.company?.message}</FieldError>
            </div>
          </div>

          <div>
            <Label htmlFor="description">Job Description *</Label>
            <textarea
              id="description"
              rows={4}
              className="w-full rounded-xl border border-input bg-surface p-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
              placeholder="Describe roles, responsibilities, required technical skills, and project goals..."
              {...register("description")}
            />
            <FieldError>{errors.description?.message}</FieldError>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="sector">Sector / Domain *</Label>
              <select
                id="sector"
                className="w-full rounded-xl border border-input bg-surface px-3 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                {...register("sector")}
              >
                {SECTORS.map((sec) => (
                  <option key={sec} value={sec}>
                    {sec}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <Label htmlFor="location">Location</Label>
              <Input
                id="location"
                icon={MapPin}
                placeholder="e.g. Bengaluru, New Delhi"
                {...register("location")}
              />
            </div>

            <div className="flex flex-col justify-end pb-2">
              <label className="flex items-center gap-2 cursor-pointer text-sm font-medium text-foreground">
                <input
                  type="checkbox"
                  className="h-4 w-4 rounded border-input text-primary focus:ring-primary"
                  {...register("is_remote")}
                />
                Remote Opportunity
              </label>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="stipend_amount">Monthly Stipend (INR)</Label>
              <Input
                id="stipend_amount"
                type="number"
                icon={DollarSign}
                placeholder="20000"
                {...register("stipend_amount")}
              />
              <FieldError>{errors.stipend_amount?.message}</FieldError>
            </div>

            <div>
              <Label htmlFor="duration_weeks">Duration (Weeks)</Label>
              <Input
                id="duration_weeks"
                type="number"
                icon={Calendar}
                placeholder="12"
                {...register("duration_weeks")}
              />
              <FieldError>{errors.duration_weeks?.message}</FieldError>
            </div>

            <div>
              <Label htmlFor="total_seats">Available Seats</Label>
              <Input
                id="total_seats"
                type="number"
                icon={Users}
                placeholder="5"
                {...register("total_seats")}
              />
              <FieldError>{errors.total_seats?.message}</FieldError>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="min_gpa">Minimum Required GPA / CGPA (out of 10)</Label>
              <Input
                id="min_gpa"
                type="number"
                step="0.1"
                icon={Award}
                placeholder="7.0"
                {...register("min_gpa")}
              />
            </div>

            <div>
              <Label htmlFor="required_degree">Required Qualification</Label>
              <select
                id="required_degree"
                className="w-full rounded-xl border border-input bg-surface px-3 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
                {...register("required_degree")}
              >
                {DEGREES.map((deg) => (
                  <option key={deg} value={deg}>
                    {deg}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Action Footer */}
          <div className="flex items-center justify-end gap-3 border-t border-border pt-4 mt-6">
            <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" loading={isSubmitting}>
              {isEditing ? "Save Changes" : "Post Internship"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}
