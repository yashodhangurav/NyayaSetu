import assert from "node:assert/strict";
import test from "node:test";
import { destination, firstIncompleteStep } from "../src/app/advocate/form-model.ts";

test("routes every application status", () => {
  assert.equal(destination("APPROVED"), "/dashboard");
  for (const status of ["DRAFT", "ACTION_REQUIRED"]) assert.equal(destination(status), "/advocate/onboarding");
  for (const status of ["SUBMITTED", "UNDER_REVIEW", "RESUBMITTED", "REJECTED", "SUSPENDED", "RE_VERIFICATION_REQUIRED"])
    assert.equal(destination(status), "/advocate/application");
});

test("requires photo and supporting documents before declaration", () => {
  const fields = {full_name:"Test Advocate", email:"applicant@example.com", phone:"+919999999999", city:"Belagavi", district:"Belagavi", languages:"Kannada",
    council:"Karnataka State Bar Council", enrolment:"KAR/101/2020", year:"2020", cop:"COP-101", education:"LLB", experience:"5", primary_practice:"Civil", courts:"Belagavi District Court",
    office_address:"Sample address", office_phone:"+919999999998", fees:"0", modes:"Office", availability:"Mondays"};
  const kinds = ["photo","enrolment","bar_id","cop","government_id","selfie","address"];
  assert.equal(firstIncompleteStep(fields, []), 1);
  assert.equal(firstIncompleteStep(fields, ["photo"]), 4);
  assert.equal(firstIncompleteStep(fields, kinds), null);
  assert.equal(firstIncompleteStep({...fields, email:"abc"}, kinds), 1);
});
