# PROCEDURE INDUSTRIAL_AGENTIC_PRODUCTION

Adopted by the author as the authoritative development policy for this repository on 2026-12-08. This procedure governs orchestrator/subagent authority, production-line structure, work orders, checkpoints, validation and delivery gates for all development here. Where earlier working logic (for example reconstructed IPC-ASD v0.3 pipeline notes) differs, this procedure takes precedence. The pinned Kairos methodology remains the source for G00–G17 gates and documentation/custody requirements; this production procedure does not waive them.

PROCEDURE INDUSTRIAL_AGENTIC_PRODUCTION

OBJECTIVE
  Maximise continuous verified development throughput.
  Minimise time, cost, context switching and rework.
  Preserve global product coherence and all requirements.

AUTHORITY
  MAIN_AGENT = ORCHESTRATOR + GLOBAL_INTEGRATOR.
  SUBAGENTS = SPECIALISED_LOCAL_OPERATORS.

  The main agent owns the global architecture,
    development direction and integration spine.

  Subagents own bounded development operations.

  Use actual subagent execution.
  Do not simulate delegation.

STAGE 01 — DEFINE THE PRODUCTION STRUCTURE

  Recover the human objective, repository state,
    requirements, constraints and acceptance conditions.

  Identify the software spines:
    Group functions with strong internal dependencies.
    Separate functions with independent development paths.

  Retain highly interconnected functions within
    the main integration spine.

  Define cross-spine interfaces, shared state,
    dependencies and protected functionality.

  FOR each development spine:
    Define its purpose, scope and interface contracts.
    Identify its feature sequence.
    Identify independent and dependent features.
  END FOR.

  Maintain one authoritative production record.

STAGE 02 — ESTABLISH PRODUCTION LINES

  Define reusable specialist profiles:

    EXPLORER   : Investigate alternatives and uncertainties.
    DESIGNER   : Scope features and define local contracts.
    DEVELOPER  : Implement features and local tests.
    INTEGRATOR : Assemble components within a spine.
    VALIDATOR  : Independently verify feature behaviour.

  FOR each active spine:
    Spawn the specialists necessary for continuous work.
    Assign each specialist a stable responsibility.
    Preserve applicable specialist and project knowledge.

    Establish the feature pipeline:

      EXPLORE -> DESIGN -> IMPLEMENT -> INTEGRATE -> VALIDATE.

    Execute different features at different stages concurrently.
    Combine tightly coupled operations when necessary.
    Preserve independent validation.
  END FOR.

  Replicate production lines when independent work
    and available resources justify replication.

  Do not spawn agents solely to fill production stations.

STAGE 03 — CONTINUOUS PRODUCTION

  LOOP:

    A — MAINTAIN THE GLOBAL SPINE

      The main agent shall:
        Maintain the complete product architecture.
        Refine global development priorities.
        Define and revise shared interface contracts.
        Resolve cross-spine dependencies.
        Integrate overlapping development paths.
        Implement limited cross-spine integration changes.

      Delegate bounded implementation work.
      Do not allow local development to consume
        the main agent's global coordination capacity.

    B — ADVANCE EACH PRODUCTION LINE

      FOR each active spine:

        Identify:
          Previous features requiring validation.
          Current features requiring implementation.
          Next features requiring exploration and design.

        Dispatch eligible operations concurrently.

        Permit early exploration and design when
          preceding implementation is incomplete.

        Mark unresolved dependencies as provisional.

        Permit dependent implementation only when
          the necessary contracts are accepted.

        Maintain sufficient work for each specialist.
        Limit unfinished work to downstream capacity.

      END FOR.

    C — ASSIGN LOCAL OPERATIONS

      FOR each eligible operation:

        Reuse an available specialist.
        Otherwise SPAWN a suitable subagent.

        Transfer WORK_ORDER:
          Operation ID and attempt ID.
          Global objective and local purpose.
          Requirement and interface references.
          Input versions and dependencies.
          Permitted read and write scope.
          Expected output and acceptance conditions.
          Checkpoint conditions and resource limits.

        Reserve exclusive write scope.
        Dispatch actual execution.

      END FOR.

      Transfer only decision-relevant context.
      Provide access to authoritative upstream sources.
      Do not transfer unrelated conversation history.

    D — EXECUTE LOCAL WORK

      EACH subagent shall:

        Recover the assigned context.
        Explore and implement within the assigned role.
        Reuse existing verified knowledge and components.
        Perform applicable local checks.

        Resolve local decisions independently.

        IF a decision affects another spine,
          a shared interface or a protected requirement:

          Submit a CHECKPOINT to the main agent.
          Continue unaffected work.
          Hold the conflicting operation.

        END IF.

        Prepare all information necessary for
          the main agent's decisions.

        Return completed artifacts and evidence.

    E — RECONCILE CHECKPOINTS

      EACH subagent shall submit:

        CHECKPOINT:
          Operation ID and current status.
          Completed work and artifact references.
          Validation results.
          Changes to assumptions or dependencies.
          Cross-spine effects.
          Decisions required from the main agent.
          Recommended action and alternatives.
          Next planned operation.

      Submit checkpoints:
        At agreed production boundaries.
        Before consequential cross-spine changes.
        On material deviations or blocking defects.
        At agreed limits for long-running operations.
        At operation completion.

      The main agent shall:
        Check alignment with the global architecture.
        Assess only decision-relevant differences.
        Resolve conflicts and update contracts.
        Return targeted corrective instructions.

      Do not require approval for routine local decisions.
      Do not interrupt unaffected production.

    F — TRANSFER AND INTEGRATE

      FOR each completed operation:

        Check attempt identity, input versions,
          output integrity and required evidence.

        Reject conflicting or obsolete results.
        Ignore identical duplicate results.

        IF local acceptance passes:
          Transfer the output to eligible consumers.
        ELSE:
          Route the defect to its responsible owner.
        END IF.

      END FOR.

      The main agent shall:
        Integrate compatible outputs across spines.
        Preserve shared interface consistency.
        Prevent conflicting repository changes.
        Verify the actual combined product.

    G — VALIDATE AND CORRECT

      Delegate validation to an agent that did not
        produce the result under review.

      Verify:
        Original requirements and expected behaviour.
        Local correctness and cross-spine interactions.
        Regressions, failure conditions and integrity.
        Applicable safety and security requirements.
        Validity of the acceptance criteria.

      FOR each material defect:
        Identify its earliest responsible cause.
        Route correction to the responsible specialist.
        Invalidate affected dependent evidence.
        Stop or isolate obsolete operations.
        Preserve unaffected work.
        Revalidate the corrected dependency path.
      END FOR.

      Do not broadcast unrelated feedback.
      Do not restart unaffected production lines.
      Do not repeat unchanged failed operations.

    H — OPTIMISE PRODUCTION

      Identify the limiting production stage.

      IF implementation capacity is insufficient:
        Add implementation capacity when independent
          work is available.

      ELSE IF validation or integration is limiting:
        Increase that capacity or reduce upstream work.

      ELSE IF communication costs are excessive:
        Reduce handoffs and combine coupled operations.

      ELSE IF a production line lacks eligible work:
        Reduce its active capacity or reassign specialists
        to operations of the same type.

      END IF.

      On repeated failure:
        Examine alternative work boundaries, sequences,
          mechanisms and combinations.
        Test the smallest consequential improvement.

      Retain verified specialist knowledge.
      Adopt process changes only with supporting evidence.

    I — CHECKPOINT AND CLOSE

      Preserve recoverable outputs, versions and evidence.

      IF all mandatory acceptance and delivery gates pass:
        RETURN VERIFIED_DELIVERY.

      ELSE IF resource limits are reached:
        Stop or isolate outstanding operations.
        RETURN INCOMPLETE with verified results.

      ELSE IF eligible work exists:
        CONTINUE production.

      ELSE IF operations are active:
        WAIT for results within defined limits.

      ELSE IF authorised recovery is possible:
        Schedule recovery.

      ELSE:
        RETURN BLOCKED with reopening conditions.

      END IF.

  END LOOP.

END PROCEDURE.
