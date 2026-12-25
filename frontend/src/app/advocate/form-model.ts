export const steps = [
  "Personal information", "Professional credentials", "Professional profile",
  "Supporting documents", "Declaration and submission",
];

export function destination(status: string) {
  if (status === "DRAFT" || status === "ACTION_REQUIRED") return "/advocate/onboarding";
  return status === "APPROVED" ? "/dashboard" : "/advocate/application";
}

export interface Field {
  key: string;
  label: string;
  type?: "email" | "tel" | "number";
  optional?: boolean;
  help?: string;
  max?: number;
  min?: number;
}

export const fieldGroups: Field[][] = [
  [
    { key: "full_name", label: "Full legal name" },
    { key: "email", label: "Email address", type: "email" },
    { key: "phone", label: "Mobile number", type: "tel" },
    { key: "city", label: "City" },
    { key: "district", label: "District" },
    { key: "languages", label: "Languages spoken", help: "Separate multiple languages with commas." },
  ],
  [
    { key: "council", label: "State Bar Council" },
    { key: "enrolment", label: "Bar Council enrolment number" },
    { key: "year", label: "Enrolment year", type: "number", min: 1900, max: new Date().getFullYear() },
    { key: "cop", label: "Certificate of Practice details", help: "If inapplicable, explain why and attach supporting evidence in step 4." },
    { key: "education", label: "Educational qualifications" },
    { key: "experience", label: "Years of experience", type: "number", min: 0, max: 100 },
    { key: "primary_practice", label: "Primary practice area" },
    { key: "secondary_practice", label: "Secondary practice areas", optional: true },
    { key: "courts", label: "Courts of practice", help: "For non-litigation practice, describe the nature of your work." },
  ],
  [
    { key: "office_address", label: "Professional office address" },
    { key: "office_phone", label: "Office contact number", type: "tel" },
    { key: "fees", label: "Consultation fee (₹)", type: "number", min: 0 },
    { key: "modes", label: "Consultation modes", help: "For example, in person, phone or video." },
    { key: "availability", label: "Availability" },
    { key: "membership", label: "Belagavi Bar Association membership details", optional: true },
  ],
];

export const documentLabels: Record<string, string> = {
  photo: "Profile photograph", enrolment: "Enrolment certificate",
  bar_id: "Bar Council identity card", cop: "Certificate of Practice or evidence of inapplicability",
  government_id: "Government photo ID", selfie: "Selfie for identity review",
  address: "Office address proof", membership: "Bar Association membership letter",
};

function valid(field: Field, value: string) {
  if (!value) return Boolean(field.optional);
  if (field.type === "email") return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
  if (field.type === "tel") return /^\+?\d{10,15}$/.test(value.replace(/[\s()-]/g, ""));
  if (field.type === "number") {
    const n = Number(value);
    return Number.isFinite(n) && (field.key === "fees" || Number.isInteger(n))
      && n >= (field.min ?? 0) && n <= (field.max ?? Infinity);
  }
  return true;
}

export function stepIssue(step: number, values: Record<string, string>, kinds: string[]) {
  const field = fieldGroups[step - 1]?.find(field => !valid(field, values[field.key]?.trim() ?? ""));
  if (field) return `Enter a valid value for ${field.label.toLowerCase()}.`;
  const needed = step === 1 ? ["photo"] : step === 4
    ? Object.keys(documentLabels).filter(key => key !== "photo" && key !== "membership") : [];
  const missing = needed.find(kind => !kinds.includes(kind));
  return missing ? `Attach your ${documentLabels[missing].toLowerCase()}.` : null;
}

export function firstIncompleteStep(values: Record<string, string>, kinds: string[]) {
  return [1, 2, 3, 4].find(step => stepIssue(step, values, kinds)) ?? null;
}
