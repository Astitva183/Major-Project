import type {
  FieldError,
  ProfileValidationResponse,
  StudentProfile,
} from "./types";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    readonly fields: FieldError[] = [],
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function readErrors(body: unknown): FieldError[] {
  if (
    !body ||
    typeof body !== "object" ||
    !("detail" in body) ||
    !Array.isArray(body.detail)
  )
    return [];
  return body.detail.flatMap((issue: unknown) => {
    if (
      !issue ||
      typeof issue !== "object" ||
      !("msg" in issue) ||
      typeof issue.msg !== "string"
    )
      return [];
    const loc =
      "loc" in issue && Array.isArray(issue.loc)
        ? issue.loc.slice(1).join(" → ")
        : "profile";
    return [{ field: loc.replaceAll("_", " "), message: issue.msg }];
  });
}

export async function validateProfile(
  profile: StudentProfile,
): Promise<ProfileValidationResponse> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 12_000);
  try {
    const response = await fetch(`${API_BASE_URL}/profiles/validate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profile),
      signal: controller.signal,
      cache: "no-store",
      credentials: "omit",
    });
    const body: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(
        response.status === 422
          ? "A few details need attention. Please check the fields below."
          : "Profile validation is unavailable right now. Your entries are still here; please try again.",
        readErrors(body),
      );
    }
    if (
      !body ||
      typeof body !== "object" ||
      !("status" in body) ||
      body.status !== "validated" ||
      !("persisted" in body) ||
      body.persisted !== false ||
      !("profile" in body)
    ) {
      throw new ApiError(
        "The server returned an unexpected response. Please try again.",
      );
    }
    return body as ProfileValidationResponse;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (controller.signal.aborted)
      throw new ApiError(
        "Validation took too long. Your entries are still here; please try again.",
      );
    throw new ApiError(
      "Could not reach the validation service. Check that the backend is running, then try again.",
    );
  } finally {
    window.clearTimeout(timeout);
  }
}
