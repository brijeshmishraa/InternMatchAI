"use client"

import { useState } from "react"
import {
  FileCheck2,
  Loader2,
  CheckCircle2,
  XCircle,
  Lightbulb,
} from "lucide-react"
import { apiFetch } from "@/services/api"
import { Modal } from "@/components/ui/Modal"
import { Button } from "@/components/ui/Button"
import { Badge } from "@/components/ui/Badge"
import { toast } from "@/store/toastStore"

interface ATSResult {
  score: number
  semantic: number
  skill: number
  matched_keywords: string[]
  missing_keywords: string[]
  tips: string[]
}

function scoreColor(n: number) {
  if (n >= 70) return "text-success"
  if (n >= 45) return "text-brand-saffron-dark"
  return "text-destructive"
}

function Bar({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-semibold text-foreground">{value}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-muted">
        <div
          className="h-full rounded-full bg-primary transition-all"
          style={{ width: `${value}%` }}
        />
      </div>
    </div>
  )
}

/**
 * ATS Score Matcher — checks the student's active resume against THIS internship
 * (keyword/skill overlap + semantic fit) and shows matched / missing keywords
 * plus tips, the way a real Applicant Tracking System would.
 */
export function ATSChecker({ internshipId }: { internshipId: string }) {
  const [open, setOpen] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ATSResult | null>(null)

  const run = async () => {
    setOpen(true)
    if (result) return
    setLoading(true)
    try {
      const res = await apiFetch<ATSResult>("/ats/score", {
        method: "POST",
        json: { internship_id: internshipId },
      })
      setResult(res)
    } catch (err: any) {
      toast.error(
        "Couldn't compute ATS score",
        err.message || "Please try again."
      )
      setOpen(false)
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <Button onClick={run} variant="outline" className="w-full">
        <FileCheck2 className="h-4 w-4" /> Check ATS Score
      </Button>

      <Modal open={open} onOpenChange={setOpen} title="ATS Score">
        {loading ? (
          <div className="flex items-center justify-center gap-2 py-10 text-muted-foreground">
            <Loader2 className="h-5 w-5 animate-spin" /> Analysing your resume…
          </div>
        ) : result ? (
          <div className="space-y-5">
            {/* Overall score */}
            <div className="text-center">
              <p
                className={`font-heading text-5xl font-extrabold ${scoreColor(
                  result.score
                )}`}
              >
                {result.score}%
              </p>
              <p className="text-sm text-muted-foreground">
                ATS match for this role
              </p>
            </div>

            {/* Signal bars */}
            <div className="space-y-2.5">
              <Bar label="Keyword / skill match" value={result.skill} />
              <Bar label="Semantic fit" value={result.semantic} />
            </div>

            {/* Matched */}
            {result.matched_keywords.length > 0 && (
              <div>
                <p className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-success">
                  <CheckCircle2 className="h-3.5 w-3.5" /> Matched keywords (
                  {result.matched_keywords.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {result.matched_keywords.map((k) => (
                    <Badge key={k} variant="success">
                      {k}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {/* Missing */}
            {result.missing_keywords.length > 0 && (
              <div>
                <p className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-brand-saffron-dark">
                  <XCircle className="h-3.5 w-3.5" /> Missing keywords (
                  {result.missing_keywords.length})
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {result.missing_keywords.map((k) => (
                    <Badge key={k} variant="saffron">
                      {k}
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            {/* Tips */}
            <div className="rounded-xl bg-muted/50 p-3">
              <p className="mb-1.5 flex items-center gap-1 text-xs font-semibold text-primary">
                <Lightbulb className="h-3.5 w-3.5" /> Tips to improve
              </p>
              <ul className="space-y-1 text-sm text-foreground">
                {result.tips.map((t, i) => (
                  <li key={i} className="flex gap-1.5">
                    <span className="text-primary">•</span>
                    <span>{t}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ) : null}
      </Modal>
    </>
  )
}
