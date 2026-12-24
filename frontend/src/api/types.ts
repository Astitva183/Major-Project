/** Mirrors backend/app/schemas/profiles.py; unknown values are explicit. */
export type Proficiency = "unknown" | "beginner" | "intermediate" | "advanced";
export type SkillPossession = "has_skill" | "does_not_have_skill" | "unknown";

export interface StudentSkill {
  name: string;
  possession: SkillPossession;
  proficiency: Proficiency;
  source: "self_reported" | "resume_self_reported";
  canonical_element_id?: string;
}

export type ContextChoice = {
  role: string;
  key: string;
  name: string;
  confirmed: true;
};
export interface StudentProfile {
  contexts?: ContextChoice[];
  education: {
    level: string | null;
    field_of_study: string | null;
    stage: "unknown" | "studying" | "completed" | "exploring";
  };
  qualifications: string[];
  projects: string[];
  certifications: string[];
  subjects: string[];
  interests: string[];
  preferred_activities: string[];
  goals: string[];
  skills: StudentSkill[];
  preferences: {
    work_environments: string[];
    locations: string[];
    willing_to_relocate: boolean | null;
    further_study: boolean | null;
    target_jurisdiction: string | null;
  };
}

export interface ProfileValidationResponse {
  status: "validated";
  persisted: false;
  message: string;
  profile: StudentProfile;
}

export interface FieldError {
  field: string;
  message: string;
}
