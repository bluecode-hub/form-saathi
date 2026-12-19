// A made-up student, so anyone can see the whole app before giving any details of their own.
import { EMPTY_PROFILE } from "./profile.js";

const ANSWERS = {
  name: "Sunita Kumari", guardian_name: "Ramesh Kumar", dob: "2008-03-10", gender: "female", mobile: "9876543210",
  address: "SAMPLE House 4, Patna, Bihar", pin: "800001", income: 250000, bpl: "no", is_student: "yes",
  college: "SAMPLE College", course: "B.Tech Computer Science", year: 1, class12_year: 2026, category: "sc", disability: "no",
};

/** Never saved on the device: consent is false. */
export function exampleProfile() {
  const updated_at = new Date().toISOString();
  return {
    ...EMPTY_PROFILE,
    consent: false,
    example: true,
    fields: Object.fromEntries(Object.entries(ANSWERS).map(([id, value]) => [id, { value, source: "example", updated_at }])),
  };
}
