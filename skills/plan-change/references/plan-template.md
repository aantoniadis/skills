---
kind: plan
---
# {{title}}

**Outcome:** {{who_needs_the_change_the_workflow_and_requested_result}}.

**Scope:** {{included_and_excluded_behavior}}. **Inspected source:** {{revision_local_changes_and_configuration}}.

**Readiness:** {{what_is_ready_what_is_blocked_and_the_decisions_or_evidence_needed}}.

{{when_choices_are_ready_to_resolve_add_Decisions_needed_now_with_recommendation_and_links_to_choices_and_blocked_slices}}

{{after_material_revisions_summarize_changed_agreements_reopened_questions_and_readiness_with_history_link_if_used}}

## Decisions

| Decision | Status | Meaning and evidence | Next action |
| --- | --- | --- | --- |
| {{stable_decision_name_and_detail_link}} | {{Agreed_Proposed_Open_Reopened_or_Superseded}} | {{choice_or_gap_with_decision_record_and_evidence}} | {{who_needs_to_decide_or_verify_what_or_none_with_reason}} |

### {{stable_decision_name}}

**Choice:** {{agreed_behavior_or_explicit_proposal}}.

**Reason:** {{workflow_benefit_tradeoff_and_rejected_alternatives}}.

**Preserved:** {{required_invariants_and_their_evidence_or_gap}}.

**Acceptance:** {{starting_condition_action_observable_outcome_and_consumer_response}}.

**Delivery:** {{links_to_named_slices_that_deliver_this_decision_even_if_blocked}}.

**Authority:** {{individual_answer_or_explicitly_authorized_autopilot_policy_with_decision_record_or_explicitly_no_agreement}}.

**Evidence:** {{support_and_limits}}.

{{repeat_for_each_consequential_decision}}

{{at_the_tested_contract_depth_add_Contract_section_from_contract_probes_otherwise_remove}}

## Behavior at a glance

| Scenario | Current | Planned | Consumer consequence | Status and evidence |
| --- | --- | --- | --- | --- |
| {{named_scenario}} | {{observed_or_source_behavior_or_unknown}} | {{agreed_target_or_labeled_candidate_or_unresolved_choice}} | {{how_the_consumer_recognizes_the_result_and_acts}} | {{decision_status_record_and_behavior_evidence_or_gap}} |

## Before and after

{{same_scenario_through_both_flows_with_material_conditions_and_limits}}

{{diagram_when_useful_with_takeaway_evidence_label_and_source_map_per_EVIDENCE.md}}

## Delivery slices

### {{slice_name}}

**Scope:** {{decision_references_controlling_code_or_interfaces_each_marked_existing_new_changed_or_removed_and_delivered_subset}}.

**Placement:** {{owner_of_each_rule_the_slice_touches_reuse_new_units_each_with_the_decision_it_makes_reshape_first_steps_and_each_corner_case_that_bends_the_design_with_its_decision_or_fits_at_one_site_from_fit_change_or_no_existing_code_touched}}.

**Depends on:** {{prerequisite_decisions_slices_or_explicit_none}}.

**Verification:** {{each_acceptance_and_preservation_check_at_the_agreed_public_seam_as_a_command_with_its_expected_result_that_an_agent_can_run_or_as_manual_steps_for_a_person_with_what_they_should_see}}.

**Readiness:** {{ready_or_blocked_with_reason_and_relevant_record}}.

{{when_rollout_or_migration_matters_name_intermediate_states_old_new_compatibility_failure_recovery_and_any_point_beyond_which_rollback_is_unavailable_with_evidence_or_open_decision}}

## Verification

| Check or scenario | Result | Evidence origin | Revision and configuration | Scope and limits |
| --- | --- | --- | --- | --- |
| {{named_check_with_record_or_decision_link}} | {{result_or_Not_run}} | {{Executed_here_Recorded_run_Source_inspected_or_Proposed}} | {{conditions_or_unknown}} | {{what_is_established_and_what_is_not}} |

{{selected_preservation_scenarios_and_material_interactions_with_evidence_or_named_gaps_reuse_the_table_above_use_a_matrix_only_when_helpful}}

## Open questions

| Blocker | What would settle it | Affected work |
| --- | --- | --- |
| {{unresolved_choice_or_factual_gap_with_evidence}} | {{decision_or_investigation_needed}} | {{links_to_dependent_delivery_slices}} |

{{keep_nonblocking_questions_in_prose_with_why_they_do_not_block_remove_the_table_when_there_are_no_blockers}}

## Evidence and record

{{source_provenance_retained_dirty_source_snapshots_accepted_risks_and_accessible_feedback_destination_history_if_useful}}

## Status and label key

{{generated_by_render_page_with_sync_labels}}
