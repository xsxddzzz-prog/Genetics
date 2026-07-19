/* ============================================================================
   MISTER MOHAMED SHABAN'S BIOETHICS & GENETIC DETECTIVE LAB
   Client-side controller
   ----------------------------------------------------------------------------
   Responsibilities:
     - Stage navigation (1 -> 2 -> 3)
     - Pedigree validation API call + per-field feedback rendering
     - Ethical option selection
     - Justification word count + AI feedback submission
     - Animated score circle rendering
   ============================================================================ */

(function () {
    'use strict';

    // ------------------------------------------------------------------
    // State
    // ------------------------------------------------------------------
    const state = {
        stage: 1,
        pedigreeValid: false,
        selectedOption: null,   // 'A' or 'B'
    };

    // ------------------------------------------------------------------
    // DOM helpers
    // ------------------------------------------------------------------
    const $  = (sel, ctx = document) => ctx.querySelector(sel);
    const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));

    const stages = {
        1: $('#stage-1'),
        2: $('#stage-2'),
        3: $('#stage-3'),
    };

    // ------------------------------------------------------------------
    // Stage navigation
    // ------------------------------------------------------------------
    function showStage(n) {
        Object.entries(stages).forEach(([k, el]) => {
            el.classList.toggle('visible', Number(k) === n);
        });
        state.stage = n;
        updateProgress();
        // Smooth scroll to top of the lab shell
        $('.lab-shell').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function updateProgress() {
        const p1 = $('#prog-1'), p2 = $('#prog-2'), p3 = $('#prog-3');
        const c1 = $('#conn-1'), c2 = $('#conn-2');

        [p1, p2, p3].forEach(p => p.classList.remove('active', 'done', 'locked'));

        if (state.stage === 1) {
            p1.classList.add('active');
            p2.classList.add('locked');
            p3.classList.add('locked');
            c1.classList.remove('done');
            c2.classList.remove('done');
        } else if (state.stage === 2) {
            p1.classList.add('done');
            p2.classList.add('active');
            p3.classList.add('locked');
            c1.classList.add('done');
            c2.classList.remove('done');
        } else if (state.stage === 3) {
            p1.classList.add('done');
            p2.classList.add('done');
            p3.classList.add('active');
            c1.classList.add('done');
            c2.classList.add('done');
        }
    }

    // ------------------------------------------------------------------
    // STAGE 1 — Pedigree validation
    // ------------------------------------------------------------------
    function collectPedigreeInputs() {
        const payload = {};
        $$('.genotype-cell input').forEach(inp => {
            payload[inp.dataset.field] = inp.value;
        });
        return payload;
    }

    async function validatePedigree() {
        const alertBox = $('#pedigreeAlert');
        const btn = $('#btnValidatePedigree');

        alertBox.classList.remove('visible', 'alert-success', 'alert-error', 'alert-info');
        btn.disabled = true;
        btn.textContent = 'Validating…';

        try {
            const resp = await fetch('/api/validate-pedigree', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(collectPedigreeInputs()),
            });
            const data = await resp.json();

            // Per-field feedback
            $$('.genotype-cell').forEach(cell => {
                const field = cell.dataset.field;
                const info = data.fields[field];
                if (!info) return;
                cell.classList.remove('correct', 'incorrect');
                cell.classList.add(info.correct ? 'correct' : 'incorrect');
                const fb = cell.querySelector('.feedback');
                if (info.correct) {
                    fb.textContent = '✓ Correct';
                } else {
                    fb.textContent = `✗ Expected: ${info.expected}`;
                }
            });

            // Overall alert
            if (data.all_correct) {
                alertBox.classList.add('visible', 'alert-success');
                alertBox.textContent = data.message;
                $('#btnGoStage2').disabled = false;
                state.pedigreeValid = true;
            } else {
                alertBox.classList.add('visible', 'alert-error');
                alertBox.textContent = data.message;
                $('#btnGoStage2').disabled = true;
            }
        } catch (err) {
            alertBox.classList.add('visible', 'alert-error');
            alertBox.textContent = 'Network error: ' + err.message + '. Is the Flask server running?';
        } finally {
            btn.disabled = false;
            btn.textContent = 'Validate Pedigree';
        }
    }

    function revealHint() {
        const alertBox = $('#pedigreeAlert');
        alertBox.classList.remove('visible', 'alert-success', 'alert-error');
        alertBox.classList.add('visible', 'alert-info');
        alertBox.textContent =
            'HINT from Mister Mohamed Shaban: Huntington\'s Disease is AUTOSOMAL DOMINANT. ' +
            'Affected individuals are HETEROZYGOUS (Hh) — they carry one mutant allele. ' +
            'Unaffected individuals are HOMOZYGOUS RECESSIVE (hh). ' +
            'The husband is untested, so his genotype could be EITHER Hh (if he inherited his father\'s mutant allele) OR hh (if he did not). ' +
            'Type his answer as: "Hh or hh".';
    }

    // ------------------------------------------------------------------
    // STAGE 2 — Option selection
    // ------------------------------------------------------------------
    function selectOption(opt) {
        state.selectedOption = opt;
        $$('.option-card').forEach(card => {
            card.classList.toggle('selected', card.dataset.option === opt);
        });
        const alertBox = $('#optionAlert');
        alertBox.classList.remove('alert-info');
        alertBox.classList.add('visible', 'alert-success');
        alertBox.textContent =
            `You selected Option ${opt}. Proceed to Stage 3 to defend your decision in writing before Mister Mohamed Shaban's AI Tribunal.`;
        $('#btnGoStage3').disabled = false;
    }

    // ------------------------------------------------------------------
    // STAGE 3 — Justification + AI feedback
    // ------------------------------------------------------------------
    function updateWordCount() {
        const text = $('#justificationText').value.trim();
        const words = text ? text.split(/\s+/).length : 0;
        $('#wordCount').textContent = `${words} word${words === 1 ? '' : 's'}`;
    }

    async function submitJustification() {
        const text = $('#justificationText').value.trim();
        const opt = state.selectedOption;

        if (!opt) {
            alert('Please select Option A or B in Stage 2 first.');
            return;
        }
        if (text.length < 10) {
            alert('Please write at least one substantive sentence (minimum 10 characters).');
            return;
        }

        const loadingEl = $('#aiLoading');
        const responseEl = $('#aiResponse');
        const btn = $('#btnSubmitJustification');

        responseEl.classList.remove('visible');
        loadingEl.style.display = 'flex';
        btn.disabled = true;
        btn.textContent = 'Evaluating…';

        try {
            const resp = await fetch('/api/ethical-feedback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ justification: text, option: opt }),
            });
            const data = await resp.json();

            // Small artificial delay for "AI thinking" effect
            await new Promise(r => setTimeout(r, 400));

            loadingEl.style.display = 'none';
            renderAIResponse(data, opt);
            responseEl.classList.add('visible');
            responseEl.scrollIntoView({ behavior: 'smooth', block: 'start' });

            $('#btnReset').style.display = 'inline-flex';
        } catch (err) {
            loadingEl.style.display = 'none';
            alert('Network error: ' + err.message + '. Is the Flask server running?');
        } finally {
            btn.disabled = false;
            btn.textContent = 'Re-evaluate Justification';
        }
    }

    function renderAIResponse(data, opt) {
        // Score number
        $('#scoreNum').textContent = data.score || 0;

        // Animate the conic-gradient score circle
        const circle = $('#scoreCircle');
        const deg = Math.round((data.score || 0) * 3.6);
        // Use crimson if low score, emerald if high
        const color = (data.score || 0) >= 60 ? '#2ecc71' : '#e74c3c';
        circle.style.background = `conic-gradient(${color} ${deg}deg, #2a3c4b ${deg}deg)`;
        // Re-set the inner text color
        const numEl = $('#scoreNum');
        numEl.style.color = color;

        // Tier & words
        $('#scoreTier').textContent = data.tier || '—';
        $('#scoreWords').textContent =
            `Bioethical Score · Certified by Mister Mohamed Shaban · ${data.word_count || 0} words analyzed`;

        // Feedback body — convert plain text to safe HTML with line breaks
        const body = $('#aiFeedbackBody');
        const safe = (data.feedback || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
        body.innerHTML = safe
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
            .replace(/\n/g, '<br>');

        // Update principle chips with matched/missing states
        const matchedKeys = new Set((data.matched_principles || []).map(p => p.key));
        const missingKeys = new Set((data.missing_principles || []).map(p => p.key));
        const labelMap = {
            autonomy: 'Autonomy',
            beneficence: 'Beneficence',
            non_maleficence: 'Non-Maleficence',
            justice: 'Justice',
            transparency: 'Transparency',
            duty_responsibility: 'Professional Duty',
            future_child: 'Future Child',
        };
        const chipsContainer = $('#principleChips');
        chipsContainer.innerHTML = '';
        Object.entries(labelMap).forEach(([key, label]) => {
            const chip = document.createElement('span');
            chip.className = 'chip';
            if (matchedKeys.has(key)) {
                chip.classList.add('matched');
                chip.textContent = '✓ ' + label;
            } else if (missingKeys.has(key)) {
                chip.classList.add('missing');
                chip.textContent = '⚠ ' + label;
            } else {
                chip.textContent = label;
            }
            chipsContainer.appendChild(chip);
        });
    }

    // ------------------------------------------------------------------
    // Reset / restart
    // ------------------------------------------------------------------
    function resetLab() {
        if (!confirm('Reset the entire lab? All progress and feedback will be cleared.')) return;
        location.reload();
    }

    // ------------------------------------------------------------------
    // Wire up event listeners
    // ------------------------------------------------------------------
    function init() {
        // Stage 1 buttons
        $('#btnValidatePedigree').addEventListener('click', validatePedigree);
        $('#btnHintPedigree').addEventListener('click', revealHint);
        $('#btnGoStage2').addEventListener('click', () => showStage(2));

        // Stage 2 buttons + option cards
        $$('.option-card').forEach(card => {
            card.addEventListener('click', () => selectOption(card.dataset.option));
        });
        $('#btnBackToStage1').addEventListener('click', () => showStage(1));
        $('#btnGoStage3').addEventListener('click', () => {
            if (!state.selectedOption) return;
            // Update Stage 3 contextual labels
            const labels = {
                A: 'Option A — Perform Secret PGD',
                B: 'Option B — Refuse Without Husband\'s Test',
            };
            $('#chosenOptionLabel').textContent = labels[state.selectedOption];
            $('#selectedOptionEcho').textContent = 'Option: ' + state.selectedOption;
            showStage(3);
        });

        // Stage 3 buttons
        $('#justificationText').addEventListener('input', updateWordCount);
        $('#btnBackToStage2').addEventListener('click', () => showStage(2));
        $('#btnSubmitJustification').addEventListener('click', submitJustification);
        $('#btnReset').addEventListener('click', resetLab);

        // Allow Enter key on single genotype inputs to advance focus
        $$('.genotype-cell input').forEach((inp, idx, arr) => {
            inp.addEventListener('keydown', e => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    if (idx < arr.length - 1) arr[idx + 1].focus();
                    else validatePedigree();
                }
            });
        });

        // Health check (silently confirms server is reachable)
        fetch('/api/health').then(r => r.json()).then(d => {
            const pill = $('#systemStatus');
            if (d.status === 'online') {
                pill.textContent = 'LAB ONLINE';
            }
        }).catch(() => {
            const pill = $('#systemStatus');
            pill.textContent = 'OFFLINE — start Flask';
            pill.style.borderColor = '#e74c3c';
            pill.style.color = '#e74c3c';
            pill.style.background = 'rgba(231, 76, 60, 0.12)';
        });

        // Initial progress paint
        updateProgress();
    }

    document.addEventListener('DOMContentLoaded', init);
})();
