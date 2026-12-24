import { useState } from "react";
import training from "../../../docs/methodology/joint/translation/loss.svg";
import comparison from "../../../docs/scibs_dev/comparison.svg";
import curves from "../../../docs/scibs_dev/curves.svg";
import Simulator from "./Simulator";
import "./research.css";

const validation = [
  ["Occupation mean", "0.5370", "0.5634", "0.8615", "1.0735"],
  ["Ridge · 0.1", "0.6170", "0.6410", "0.7812", "1.0000"],
  ["GCN · centered", "0.6318", "0.6527", "0.7661", "0.9945"],
  ["Graph-free control", "0.6372", "0.6517", "0.7697", "0.9970"],
  ["GMF · 132 inputs", "0.6260", "0.6572", "0.7763", "0.9960"],
  ["Fusion · GMF only", "0.6260", "0.6572", "0.7763", "0.9960"],
];
const held = [
  ["Occupation mean", "0.5503", "0.5583", "0.8787", "1.1034", "0.0011"],
  ["Ridge · 1", "0.5609", "0.5830", "0.8604", "1.0887", "0.0058"],
  ["GCN", "0.1906", "0.2467", "0.9044", "1.1416", "9.0155"],
  ["GMF", "0.5139", "0.5582", "0.8776", "1.0978", "0.0232"],
  ["Fusion · GMF only", "0.5139", "0.5582", "0.8776", "1.0978", "13.8051"],
];
function Scores({ test = false }: { test?: boolean }) {
  return (
    <div
      className="research-scroll"
      tabIndex={0}
      role="region"
      aria-label={
        test ? "Original test results" : "Development validation results"
      }
    >
      <table>
        <thead>
          <tr>
            {[
              "Method",
              "NDCG@5 ↑",
              "NDCG@10 ↑",
              "MAE ↓",
              "RMSE ↓",
              ...(test ? ["Warm ms ↓"] : []),
            ].map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {(test ? held : validation).map(([name, ...data]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              {data.map((n, i) => (
                <td key={i}>{n}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Findings() {
  return (
    <>
      <section>
        <small>Historical comparison · joint_kg_weighted · seed 42</small>
        <h2>Word2Vec–TransE joint GCN–GMF</h2>
        <p>
          Six academic means guide two graph layers. The model averages the
          graph and GMF interaction vectors before predicting interest for 48
          occupations. The full catalogue remains available for browsing.
        </p>
        <div className="lab-notes">
          <div>
            <h3>0.63176 NDCG@10</h3>Comparison seed · 43 development students
          </div>
          <div>
            <h3>0.63629 NDCG@10</h3>Weighted Sum · three-seed mean on the same
            students
          </div>
        </div>
        <p>
          We selected this design to demonstrate weighted interaction fusion.
          Concatenated Sum (0.64351) and Neighbor (0.64521) ranked higher on
          average. Reused validation data cannot establish graph superiority or
          independent performance.
        </p>
        <details>
          <summary>Training curves · CC-KG1</summary>
          <p className="chart-hint">
            Scroll sideways within wide charts and tables to see all values.
          </p>
          <div
            className="research-scroll"
            role="region"
            aria-label="Joint training losses"
            tabIndex={0}
          >
            <img
              src={training}
              alt="Recorded CC-KG1 losses for public graph representations and supervised interest models"
            />
          </div>
        </details>
        <details>
          <summary>Offline extension · unseen occupations</summary>
          <p>
            Six folds each held out eight occupations. Graph-generated factors
            outperformed random rewiring on average but missed the prespecified
            criterion. Description-only ranking did better. This study does not
            extend the deployed panel.
          </p>
        </details>
      </section>
      <h2>Historical comparisons</h2>
      <div className="research-summary">
        <div>
          <small>Original test · 44 students</small>
          <strong>Ridge led the original comparison</strong>0.5830 NDCG@10 · 95%
          CI 0.5127–0.6399
        </div>
        <div>
          <small>Development · 43 students</small>
          <strong>GMF led this earlier comparison</strong>0.6572 NDCG@10 · mean
          across three seeds
        </div>
      </div>
      <p>
        These groups and model versions differ. Comparing their scores cannot
        establish improvement on unseen students.
      </p>
      <section>
        <small>01 / Original held-out test · 70be67d</small>
        <h2>How well did the original models rank interests?</h2>
        <p>
          204 training, 43 validation and 44 test students from one cohort. Only
          archived aggregates are shown. No optimized model was evaluated on
          this test partition.
        </p>
        <Scores test />
        <p>
          Higher NDCG means that occupations with stronger reported interest
          appeared earlier. Lower MAE and RMSE mean smaller errors on the 1–5
          scale. The interval above uses 1,000 student bootstrap resamples.
        </p>
      </section>
      <section>
        <small>02 / Development validation · e21685c</small>
        <h2>What changed during optimization?</h2>
        <p>
          48 configurations × 3 seeds. Checkpoint selection reused the same 43
          students. The ranking estimates may be optimistic. Baselines are
          deterministic.
        </p>
        <Scores />
        <div className="lab-notes">
          <div>
            <h3>Graph ablation</h3>Removing messages gave 0.6517 versus 0.6527
            NDCG@10 with edges. The difference changed sign across seeds.
            Learned occupation factors helped, but the contribution of the edges
            remains uncertain.
          </div>
          <div>
            <h3>Questionnaire inputs</h3>GMF scored 0.6432 with six composites,
            0.6441 with items and 0.6572 with both. The extra inputs did not
            consistently help GCN or ridge.
          </div>
          <div>
            <h3>Warm latency</h3>Full GCN logits went from 0.6627 to 0.0170 ms
            with caching. Selected fusion went from 0.6685 to 0.0182 ms with
            caching and branch skipping. Median of 43 single rows on Apple
            Silicon, excluding setup and transport.
          </div>
        </div>
        {[
          [
            comparison,
            "Architecture comparisons",
            "Validation NDCG at 10 across models and seeds",
          ],
          [
            curves,
            "Training curves",
            "Training loss, validation loss and validation ranking over epochs",
          ],
        ].map(([src, title, alt]) => (
          <details key={title}>
            <summary>{title}</summary>
            <div
              className="research-scroll"
              role="region"
              aria-label={title}
              tabIndex={0}
            >
              <img src={src} alt={alt} />
            </div>
          </details>
        ))}
        <p>
          Both fusion searches selected zero graph weight. A fresh independent
          cohort is needed to evaluate the frozen candidates.
        </p>
      </section>
    </>
  );
}
const steps = [
  [
    "O*NET graph",
    "Software Developers",
    "Programming",
    "Systems Analysis",
    "Active Learning",
    "Three real skill neighbors of Software Developers (15-1252.00). The public projection connects occupations to skills, interests and activities through 39,540 undirected links across 1,142 nodes. No student is a node.",
  ],
  [
    "Semantic inputs",
    "388 inputs",
    "Concept text",
    "384 MiniLM values",
    "4 node-type flags",
    "A frozen sentence encoder represents concept text. Occupations begin with a type flag and zero semantic coordinates. Their neighbors provide the semantic information.",
  ],
  [
    "GCN",
    "Occupation vector",
    "Normalized neighbors",
    "Two layers · width 32",
    "Center + add factor",
    "Each layer aggregates normalized messages including a self-loop. A residual path retains earlier signals. The centered occupation vectors gain learned factors, then interact with a projection of six composites. The matched control keeps the layers and removes neighbor messages.",
  ],
  [
    "GMF",
    "Ordinal interest",
    "60 items + 6 means",
    "Student projection",
    "Occupation factor",
    "Training-only scaling and missing indicators give 132 inputs. A linear projection produces 32 values. Elementwise multiplication with each learned occupation factor feeds a scoring head. Four ordered thresholds yield an expected rating between 1 and 5.",
  ],
  [
    "Fusion",
    "Expected rating",
    "GCN × 0",
    "GMF × 1",
    "48 ratings",
    "Both logit and rating blends favored GMF alone on validation. The frozen endpoint can skip GCN. The simulator computes GCN separately for comparison. No weights are adjusted here.",
  ],
];
// Read the four nodes as three left-hand components and the right-hand output.
// Directed steps show dependencies. Only the first view represents actual graph edges.
const paths = [
  ["M182 42 Q210 42 231 110", "M182 110 H231", "M182 178 Q210 178 231 110"],
  ["M93 66 V86", "M182 110 H231", "M182 178 Q215 178 231 125"],
  ["M93 66 V86", "M93 134 V154", "M182 178 Q215 178 231 125"],
  ["M93 66 V86", "M182 110 H231", "M182 178 Q215 178 231 125"],
  ["M182 42 Q215 42 231 95", "M182 110 H231", "M323 139 Q323 178 182 178"],
];
function Architecture() {
  const [active, setActive] = useState(0);
  const [title, center, ...rest] = steps[active];
  return (
    <section>
      <small>Interest component alone · fictional Spatial thinker</small>
      <h2>How Mathematicians ranked second</h2>
      <ol className="trace">
        <li>
          <strong>Student.</strong> Reverse items 4 and 7 in each domain. The
          six means in model order [6, 7, 4, 6, 3, 4] become 12 standardized
          inputs including missing flags, then 32 student coordinates.
        </li>
        <li>
          <strong>Graph.</strong> Word2Vec initializes TransE on 31,632 observed
          training triples. Each of two Sum layers weights eight sampled
          neighbors using student–relation dot products and softmax. Science
          receives 0.0003024 attention in the first layer.
        </li>
        <li>
          <strong>Interaction.</strong> At the first coordinate, multiply the
          student value 1.6370052 by the graph output 0.4869379 and separately
          by the learned factor 0.2797429. The mean of 0.7971199 and 0.4579406
          is 0.6275302.
        </li>
        <li>
          <strong>Ordinal readout.</strong> All 32 coordinates produce a score
          of 0.115210 including biases. Add four threshold probabilities to one
          for 3.090495 / 5. Aerospace Engineers ranked first at 3.189918 / 5.
          These are fictional predictions with no observed outcome.
        </li>
      </ol>
      <small>Historical simulator · separate models</small>
      <h2>Earlier GCN and GMF score fusion</h2>
      <div className="lab-actions">
        {steps.map(([name], i) => (
          <button
            key={name}
            aria-pressed={i === active}
            onClick={() => setActive(i)}
          >
            {i + 1}. {name}
          </button>
        ))}
      </div>
      <div className="lab-figure" aria-live="polite">
        <svg viewBox="0 0 420 220" role="img" aria-label={title + " diagram"}>
          <defs>
            <marker
              id="step-arrow"
              markerWidth="7"
              markerHeight="7"
              refX="7"
              refY="3.5"
              orient="auto"
            >
              <path d="M0 0 L7 3.5 L0 7Z" fill="#86d9c4" />
            </marker>
          </defs>
          {rest.slice(0, 3).map((label, i) => (
            <g key={label}>
              <rect
                x="5"
                y={18 + i * 68}
                width="177"
                height="48"
                rx="9"
                fill="#edf9f5"
              />
              <text x="93" y={47 + i * 68}>
                {label}
              </text>
            </g>
          ))}
          <rect x="231" y="81" width="185" height="58" rx="11" fill="#8ce2c7" />
          <text x="323" y="115">
            {center}
          </text>
          {paths[active].map((d, i) => (
            <path
              key={d}
              d={d}
              fill="none"
              stroke="#86d9c4"
              strokeWidth="2"
              strokeDasharray={active === 4 && i === 0 ? "4 4" : undefined}
              markerEnd={active === 0 ? undefined : "url(#step-arrow)"}
            />
          ))}
        </svg>
        <div>
          <h3>{title}</h3>
          <p>{rest[3]}</p>
          <small>
            {active === 0
              ? "Selected graph edges"
              : "Conceptual components · schematic"}
          </small>
        </div>
      </div>
    </section>
  );
}
export default function Research() {
  const [tab, setTab] = useState(0);
  return (
    <div className="research">
      <div className="eyebrow">RESEARCH LAB / SCIBS</div>
      <h1>Occupation interest study</h1>
      <p className="lab-intro">
        Experimental interest predictions for 48 provisionally mapped
        occupations. These scores do not measure career suitability or recommend
        employment. Ordinary CC-SK1 results use confirmed skills without academic
        responses. The historical questionnaire and blend are available only
        in research comparisons. SCIBS results below evaluate interest models only. The optional
        simulator compares earlier models using separate fictional answers.
      </p>
      <div className="lab-actions" role="group" aria-label="Research views">
        {["Results dashboard", "Model walkthrough", "Try a simulation"].map(
          (name, i) => (
            <button
              key={name}
              onClick={() => setTab(i)}
              aria-pressed={tab === i}
            >
              {name}
            </button>
          ),
        )}
      </div>
      {tab === 0 && <Findings />}
      {tab === 1 && <Architecture />}
      <div hidden={tab !== 2}>
        <Simulator />
      </div>
      <p className="lab-source">
        Adapted from the O*NET® 31.0 Database by USDOL/ETA under{" "}
        <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
        Selected files were normalized and reorganized. USDOL/ETA has not
        approved, endorsed or tested these modifications. ·{" "}
        <a href="https://www.mdpi.com/2079-3200/12/7/63">SCIBS study</a>
      </p>
    </div>
  );
}
