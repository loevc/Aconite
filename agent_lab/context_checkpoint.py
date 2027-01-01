"""并行诊断会话的离线恢复。每条流的位置从 1 开始。"""

import json
import sqlite3
import zlib
from collections import deque
from contextlib import closing, contextmanager
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from struct import Struct
from tempfile import SpooledTemporaryFile, TemporaryDirectory
from threading import Condition, Lock
from types import MappingProxyType


@dataclass(frozen=True)
class Dependency:
    stream: str
    position: int
    source: str
    required: int


CASES = {"checkpoint-demo": (), "checkpoint-cascade": (421,), "checkpoint-catchup": (421,),
         "checkpoint-fetch-demo": (), "checkpoint-fetch-limit": (422,),
         "checkpoint-fetch-flow": (421, 422),
         "checkpoint-gap-demo": (), "checkpoint-gap-chain": (423,),
         "checkpoint-gap-flow": (422, 423),
         "checkpoint-batch-demo": (), "checkpoint-batch-budget": (424,),
         "checkpoint-batch-flow": (422, 424),
         "checkpoint-replay-demo": (), "checkpoint-replay-rounds": (425,),
         "checkpoint-replay-flow": (421, 425),
         "checkpoint-seal-demo": (), "checkpoint-seal-retry": (426,),
         "checkpoint-seal-flow": (425, 426),
         "checkpoint-lease-demo": (), "checkpoint-lease-expiry": (427,),
         "checkpoint-lease-flow": (426, 427),
         "checkpoint-wake-demo": (), "checkpoint-wake-overlap": (428,),
         "checkpoint-wake-flow": (427, 428),
         "checkpoint-timer-demo": (), "checkpoint-timer-race": (429,),
         "checkpoint-timer-flow": (428, 429),
         "checkpoint-action-demo": (), "checkpoint-action-race": (430,),
         "checkpoint-action-flow": (426, 427, 428, 429, 430),
         "checkpoint-snapshot-demo": (), "checkpoint-snapshot-mix": (431,),
         "checkpoint-snapshot-flow": (430, 431),
         "checkpoint-reserve-demo": (), "checkpoint-reserve-race": (432,),
         "checkpoint-reserve-flow": (430, 431, 432),
         "checkpoint-outbox-demo": (), "checkpoint-outbox-restart": (433,),
         "checkpoint-outbox-flow": (432, 433),
         "checkpoint-delivery-demo": (), "checkpoint-delivery-retry": (434,),
         "checkpoint-delivery-flow": (433, 434),
         "checkpoint-commit-demo": (), "checkpoint-commit-race": (435,),
         "checkpoint-commit-flow": (434, 435),
         "checkpoint-fence-demo": (), "checkpoint-fence-aba": (436,),
         "checkpoint-fence-flow": (435, 436),
         "checkpoint-publish-demo": (), "checkpoint-publish-race": (437,),
         "checkpoint-publish-flow": (421, 436, 437),
         "checkpoint-receipt-demo": (), "checkpoint-receipt-lag": (438,),
         "checkpoint-receipt-flow": (437, 438),
         "checkpoint-watermark-demo": (), "checkpoint-watermark-gap": (439,),
         "checkpoint-watermark-flow": (438, 439),
         "checkpoint-refill-demo": (), "checkpoint-refill-budget": (440,),
         "checkpoint-refill-flow": (439, 440),
         "checkpoint-credit-demo": (), "checkpoint-credit-wake": (441,),
         "checkpoint-credit-flow": (439, 440, 441),
         "checkpoint-share-demo": (), "checkpoint-share-queue": (442,),
         "checkpoint-share-flow": (441, 442),
         "checkpoint-grant-demo": (), "checkpoint-grant-race": (443,),
         "checkpoint-grant-flow": (442, 443),
         "checkpoint-finish-demo": (), "checkpoint-finish-lock": (444,),
         "checkpoint-finish-flow": (443, 444),
         "checkpoint-scan-demo": (), "checkpoint-scan-pages": (445,),
         "checkpoint-scan-flow": (444, 445),
         "checkpoint-claim-demo": (), "checkpoint-claim-expiry": (446,),
         "checkpoint-claim-flow": (445, 446),
         "checkpoint-ack-demo": (), "checkpoint-ack-late": (447,),
         "checkpoint-ack-flow": (445, 446, 447),
         "checkpoint-audit-demo": (), "checkpoint-audit-gaps": (448,),
         "checkpoint-audit-flow": (447, 448),
         "checkpoint-view-demo": (), "checkpoint-view-pages": (449,),
         "checkpoint-view-flow": (448, 449),
         "checkpoint-pressure-demo": (), "checkpoint-pressure-band": (450,),
         "checkpoint-pressure-flow": (449, 450),
         "checkpoint-detach-demo": (), "checkpoint-detach-limit": (451,),
         "checkpoint-detach-flow": (448, 449, 451),
         "checkpoint-spool-demo": (), "checkpoint-spool-limit": (452,),
         "checkpoint-spool-flow": (448, 449, 452),
         "checkpoint-consume-demo": (), "checkpoint-consume-short": (453,),
         "checkpoint-consume-flow": (452, 453),
         "checkpoint-findings-demo": (), "checkpoint-findings-diff": (454,),
         "checkpoint-findings-flow": (453, 454),
         "checkpoint-parse-demo": (), "checkpoint-parse-errors": (455,),
         "checkpoint-parse-flow": (454, 455),
         "checkpoint-repair-demo": (), "checkpoint-repair-cycle": (456,),
         "checkpoint-repair-flow": (454, 455, 456),
         "checkpoint-review-demo": (), "checkpoint-review-regression": (457,),
         "checkpoint-review-flow": (454, 457),
         "checkpoint-rebase-demo": (), "checkpoint-rebase-refresh": (458,),
         "checkpoint-rebase-flow": (454, 457, 458),
         "checkpoint-merge-demo": (), "checkpoint-merge-conflict": (459,),
         "checkpoint-merge-flow": (454, 459),
         "checkpoint-choice-demo": (), "checkpoint-choice-stale": (460,),
         "checkpoint-choice-flow": (459, 460),
         "checkpoint-history-demo": (), "checkpoint-history-trim": (461,),
         "checkpoint-history-flow": (460, 461),
         "checkpoint-suffix-demo": (), "checkpoint-suffix-gap": (462,),
         "checkpoint-suffix-flow": (461, 462),
         "checkpoint-revision-demo": (), "checkpoint-revision-group": (463,),
         "checkpoint-revision-flow": (462, 463),
         "checkpoint-chunk-demo": (), "checkpoint-chunk-stop": (464,),
         "checkpoint-chunk-flow": (461, 464),
         "checkpoint-rechunk-demo": (), "checkpoint-rechunk-seal": (465,),
         "checkpoint-rechunk-flow": (464, 465),
         "checkpoint-trigger-demo": (), "checkpoint-trigger-abort": (466,),
         "checkpoint-trigger-flow": (465, 466),
         "checkpoint-probe-demo": (), "checkpoint-probe-duplicate": (467,),
         "checkpoint-probe-flow": (466, 467),
         "checkpoint-minimax-demo": (), "checkpoint-minimax-plan": (468,),
         "checkpoint-minimax-flow": (467, 468),
         "checkpoint-replan-demo": (), "checkpoint-replan-timeout": (469,),
         "checkpoint-replan-flow": (468, 469),
         "checkpoint-transfer-demo": (), "checkpoint-transfer-edit": (470,),
         "checkpoint-transfer-flow": (469, 470),
         "checkpoint-reconcile-demo": (), "checkpoint-reconcile-conflict": (471,),
         "checkpoint-reconcile-flow": (470, 471),
         "checkpoint-ground-demo": (), "checkpoint-ground-cycle": (472,),
         "checkpoint-ground-flow": (471, 472),
         "checkpoint-sources-demo": (), "checkpoint-sources-share": (473,),
         "checkpoint-sources-flow": (472, 473),
         "checkpoint-rank-demo": (), "checkpoint-rank-limit": (474,),
         "checkpoint-rank-flow": (473, 474),
         "checkpoint-race-demo": (), "checkpoint-race-early": (475,),
         "checkpoint-race-flow": (474, 475),
         "checkpoint-drain-demo": (), "checkpoint-drain-pending": (476,),
         "checkpoint-drain-flow": (475, 476),
         "checkpoint-route-demo": (), "checkpoint-route-full": (477,),
         "checkpoint-route-flow": (476, 477),
         "checkpoint-waiters-demo": (), "checkpoint-waiters-yield": (478,),
         "checkpoint-waiters-flow": (477, 478),
         "checkpoint-park-demo": (), "checkpoint-park-idle": (479,),
         "checkpoint-park-flow": (478, 479),
         "checkpoint-signal-demo": (), "checkpoint-signal-close": (480,),
         "checkpoint-signal-flow": (479, 480),
         "checkpoint-ring-demo": (), "checkpoint-ring-wrap": (481,),
         "checkpoint-ring-flow": (480, 481),
         "checkpoint-bridge-demo": (), "checkpoint-bridge-conflict": (482,),
         "checkpoint-bridge-flow": (481, 482),
         "checkpoint-block-demo": (), "checkpoint-block-corrupt": (483,),
         "checkpoint-block-flow": (482, 483),
         "checkpoint-index-demo": (), "checkpoint-index-gap": (484,),
         "checkpoint-index-flow": (483, 484),
         "checkpoint-pin-demo": (), "checkpoint-pin-switch": (485,),
         "checkpoint-pin-flow": (484, 485),
         "checkpoint-stream-demo": (), "checkpoint-stream-stop": (486,),
         "checkpoint-stream-flow": (485, 486),
         "checkpoint-multi-demo": (), "checkpoint-multi-conflict": (487,),
         "checkpoint-multi-flow": (486, 487),
         "checkpoint-fanin-demo": (), "checkpoint-fanin-plan": (488,),
         "checkpoint-fanin-flow": (487, 488),
         "checkpoint-quota-demo": (), "checkpoint-quota-tight": (489,),
         "checkpoint-quota-flow": (488, 489),
         "checkpoint-sweep-demo": (), "checkpoint-sweep-race": (490,),
         "checkpoint-sweep-flow": (489, 490),
         "checkpoint-delete-demo": (), "checkpoint-delete-rollback": (491,),
         "checkpoint-delete-flow": (490, 491),
         "checkpoint-batchpin-demo": (), "checkpoint-batchpin-stale": (492,),
         "checkpoint-batchpin-flow": (491, 492),
         "checkpoint-unpin-demo": (), "checkpoint-unpin-overlap": (493,),
         "checkpoint-unpin-flow": (492, 493),
         "checkpoint-grace-demo": (), "checkpoint-grace-boundary": (494,),
         "checkpoint-grace-flow": (493, 494),
         "checkpoint-tune-demo": (), "checkpoint-tune-cost": (495,),
         "checkpoint-tune-flow": (494, 495),
         "checkpoint-backtest-demo": (), "checkpoint-backtest-shift": (496,),
         "checkpoint-backtest-flow": (495, 496),
         "checkpoint-overrun-demo": (), "checkpoint-overrun-gap": (497,),
         "checkpoint-overrun-flow": (496, 497),
         "checkpoint-attribution-demo": (), "checkpoint-attribution-offset": (498,),
         "checkpoint-attribution-flow": (497, 498),
         "checkpoint-leaveout-demo": (), "checkpoint-leaveout-flip": (499,),
         "checkpoint-leaveout-flow": (498, 499),
         "checkpoint-diagnose-demo": (), "checkpoint-diagnose-revision": (500,),
         "checkpoint-diagnose-flow": (497, 498, 499, 500),
         "checkpoint-verdict-demo": (), "checkpoint-verdict-amount": (501,),
         "checkpoint-verdict-flow": (500, 501),
         "checkpoint-refine-demo": (), "checkpoint-refine-partial": (502,),
         "checkpoint-refine-flow": (501, 502),
         "checkpoint-shards-demo": (), "checkpoint-shards-repeat": (503,),
         "checkpoint-shards-flow": (502, 503),
         "checkpoint-routes-demo": (), "checkpoint-routes-overlap": (504,),
         "checkpoint-routes-flow": (503, 504),
         "checkpoint-route-diff-demo": (), "checkpoint-route-diff-split": (505,),
         "checkpoint-route-diff-flow": (504, 505),
         "checkpoint-volume-demo": (), "checkpoint-volume-tighten": (506,),
         "checkpoint-volume-flow": (505, 506),
         "checkpoint-layout-demo": (), "checkpoint-layout-forged": (507,),
         "checkpoint-layout-flow": (506, 507),
         "checkpoint-construct-demo": (), "checkpoint-construct-order": (508,),
         "checkpoint-construct-flow": (507, 508),
         "checkpoint-count-demo": (), "checkpoint-count-batches": (509,),
         "checkpoint-count-flow": (508, 509),
         "checkpoint-capacity-demo": (), "checkpoint-capacity-skew": (510,),
         "checkpoint-capacity-flow": (509, 510),
         "checkpoint-binomial-demo": (), "checkpoint-binomial-late": (511,),
         "checkpoint-binomial-flow": (510, 511),
         "checkpoint-stops-demo": (), "checkpoint-stops-overlap": (512,),
         "checkpoint-stops-flow": (511, 512),
         "checkpoint-calibrate-demo": (), "checkpoint-calibrate-carry": (513,),
         "checkpoint-calibrate-flow": (512, 513),
         "checkpoint-shift-demo": (), "checkpoint-shift-delay": (514,),
         "checkpoint-shift-flow": (513, 514),
         "checkpoint-mixture-demo": (), "checkpoint-mixture-delay": (515,),
         "checkpoint-mixture-flow": (514, 515),
         "checkpoint-decompose-demo": (), "checkpoint-decompose-reversal": (516,),
         "checkpoint-decompose-flow": (515, 516),
         "checkpoint-round-demo": (), "checkpoint-round-tie": (517,),
         "checkpoint-round-flow": (516, 517),
         "checkpoint-precision-demo": (), "checkpoint-precision-limit": (518,),
         "checkpoint-precision-flow": (517, 518),
         "checkpoint-explain-demo": (), "checkpoint-explain-greedy": (519,),
         "checkpoint-explain-flow": (518, 519),
         "checkpoint-proof-demo": (), "checkpoint-proof-gap": (520,),
         "checkpoint-proof-flow": (519, 520),
         "checkpoint-stamp-demo": (), "checkpoint-stamp-busy": (521,),
         "checkpoint-stamp-flow": (520, 521),
         "checkpoint-join-demo": (), "checkpoint-join-replay": (522,),
         "checkpoint-join-flow": (521, 522),
         "checkpoint-origin-demo": (), "checkpoint-origin-split": (523,),
         "checkpoint-origin-flow": (522, 523),
         "checkpoint-omit-demo": (), "checkpoint-omit-repeat": (524,),
         "checkpoint-omit-flow": (523, 524),
         "checkpoint-tally-demo": (), "checkpoint-tally-clash": (525,),
         "checkpoint-tally-flow": (524, 525),
         "checkpoint-batchcut-demo": (), "checkpoint-batchcut-sparse": (526,),
         "checkpoint-batchcut-flow": (525, 526),
         "checkpoint-dropcut-demo": (), "checkpoint-dropcut-tail": (527,),
         "checkpoint-dropcut-flow": (526, 527),
         "checkpoint-outage-demo": (), "checkpoint-outage-duplicate": (528,),
         "checkpoint-outage-flow": (527, 528),
         "checkpoint-suspect-demo": (), "checkpoint-suspect-group": (529,),
         "checkpoint-suspect-flow": (528, 529),
         "checkpoint-dispute-demo": (), "checkpoint-dispute-source": (530,),
         "checkpoint-dispute-flow": (529, 530),
         "checkpoint-lineage-demo": (), "checkpoint-lineage-cycle": (531,),
         "checkpoint-lineage-flow": (530, 531),
         "checkpoint-cluster-demo": (), "checkpoint-cluster-bridge": (532,),
         "checkpoint-cluster-flow": (531, 532),
         "checkpoint-unlink-demo": (), "checkpoint-unlink-repeat": (533,),
         "checkpoint-unlink-flow": (532, 533),
         "checkpoint-lapse-demo": (), "checkpoint-lapse-boundary": (534,),
         "checkpoint-lapse-flow": (532, 533, 534),
         "checkpoint-exposure-demo": (), "checkpoint-exposure-tabs": (535,),
         "checkpoint-exposure-flow": (534, 535),
         "checkpoint-censor-demo": (), "checkpoint-censor-clash": (536,),
         "checkpoint-censor-flow": (535, 536),
         "checkpoint-peakset-demo": (), "checkpoint-peakset-gap": (537,),
         "checkpoint-peakset-flow": (535, 536, 537),
         "checkpoint-peakmass-demo": (), "checkpoint-peakmass-hole": (538,),
         "checkpoint-peakmass-flow": (535, 537, 538),
         "checkpoint-peakgrid-demo": (), "checkpoint-peakgrid-axis": (539,),
         "checkpoint-peakgrid-flow": (538, 539),
         "checkpoint-peakrange-demo": (), "checkpoint-peakrange-none": (540,),
         "checkpoint-peakrange-flow": (539, 540),
         "checkpoint-peakrank-demo": (), "checkpoint-peakrank-tie": (541,),
         "checkpoint-peakrank-flow": (540, 541),
         "checkpoint-peakstop-demo": (), "checkpoint-peakstop-hole": (542,),
         "checkpoint-peakstop-flow": (541, 542),
         "checkpoint-peakproof-demo": (), "checkpoint-peakproof-tie": (543,),
         "checkpoint-peakproof-flow": (542, 543),
         "checkpoint-peakmust-demo": (), "checkpoint-peakmust-pair": (544,),
         "checkpoint-peakmust-flow": (543, 544),
         "checkpoint-peakcore-demo": (), "checkpoint-peakcore-order": (545,),
         "checkpoint-peakcore-flow": (544, 545),
         "checkpoint-peakplan-demo": (), "checkpoint-peakplan-tie": (546,),
         "checkpoint-peakplan-flow": (545, 546),
         "checkpoint-peakcost-demo": (), "checkpoint-peakcost-overlap": (547,),
         "checkpoint-peakcost-flow": (546, 547),
         "checkpoint-reprice-demo": (), "checkpoint-reprice-recover": (548,),
         "checkpoint-reprice-flow": (547, 548),
         "checkpoint-rescale-demo": (), "checkpoint-rescale-tight": (549,),
         "checkpoint-rescale-flow": (547, 548, 549),
         "checkpoint-rebalance-demo": (), "checkpoint-rebalance-reroute": (550,),
         "checkpoint-rebalance-flow": (547, 549, 550),
         "checkpoint-cut-demo": (),
         "checkpoint-cut-gap": (551,),
         "checkpoint-cut-flow": (547, 550, 551),
         "checkpoint-roles-demo": (),
         "checkpoint-roles-chain": (552,),
         "checkpoint-roles-flow": (551, 552),
         "checkpoint-pins-demo": (),
         "checkpoint-pins-budget": (553,),
         "checkpoint-pins-flow": (552, 553),
         "checkpoint-chain-demo": (),
         "checkpoint-chain-tie": (554,),
         "checkpoint-chain-flow": (553, 554),
         "checkpoint-relief-demo": (),
         "checkpoint-relief-overlap": (555,),
         "checkpoint-relief-flow": (554, 555),
         "checkpoint-penalty-demo": (),
         "checkpoint-penalty-locked": (556,),
         "checkpoint-penalty-flow": (554, 556),
         "checkpoint-meter-demo": (),
         "checkpoint-meter-cache": (557,),
         "checkpoint-meter-flow": (556, 557),
         "checkpoint-prefix-demo": (),
         "checkpoint-prefix-drift": (558,),
         "checkpoint-prefix-flow": (557, 558),
         "checkpoint-record-demo": (),
         "checkpoint-record-failure": (559,),
         "checkpoint-record-flow": (557, 558, 559),
         "checkpoint-extend-demo": (),
         "checkpoint-extend-conflict": (560,),
         "checkpoint-extend-flow": (558, 559, 560),
         "checkpoint-intern-demo": (),
         "checkpoint-intern-drift": (561,),
         "checkpoint-intern-flow": (560, 561),
         "checkpoint-expand-demo": (),
         "checkpoint-expand-indirect": (562,),
         "checkpoint-expand-flow": (561, 562),
         "checkpoint-relocate-demo": (),
         "checkpoint-relocate-collision": (563,),
         "checkpoint-relocate-flow": (562, 563),
         "checkpoint-splice-demo": (),
         "checkpoint-splice-conflict": (564,),
         "checkpoint-splice-flow": (562, 563, 564),
         "checkpoint-stage-demo": (),
         "checkpoint-stage-late": (565,),
         "checkpoint-stage-flow": (564, 565),
         "checkpoint-triage-demo": (),
         "checkpoint-triage-pair": (566,),
         "checkpoint-triage-flow": (565, 566),
         "checkpoint-amplify-demo": (),
         "checkpoint-amplify-expiry": (567,),
         "checkpoint-amplify-flow": (566, 567),
         "checkpoint-forecast-demo": (),
         "checkpoint-forecast-tie": (568,),
         "checkpoint-forecast-flow": (567, 568),
         "checkpoint-burst-demo": (),
         "checkpoint-burst-batch": (569,),
         "checkpoint-burst-flow": (567, 568, 569),
         "checkpoint-deadline-demo": (),
         "checkpoint-deadline-tie": (570,),
         "checkpoint-deadline-flow": (569, 570),
         "checkpoint-overload-demo": (),
         "checkpoint-overload-split": (571,),
         "checkpoint-overload-flow": (570, 571),
         "checkpoint-deficit-demo": (),
         "checkpoint-deficit-merge": (572,),
         "checkpoint-deficit-flow": (570, 571, 572),
         "checkpoint-certify-demo": (),
         "checkpoint-certify-duplicate": (573,),
         "checkpoint-certify-flow": (570, 572, 573),
         "checkpoint-marginal-demo": (),
         "checkpoint-marginal-backward": (574,),
         "checkpoint-marginal-flow": (573, 574),
         "checkpoint-joint-demo": (),
         "checkpoint-joint-reroute": (575,),
         "checkpoint-joint-flow": (574, 575),
         "checkpoint-rollout-demo": (),
         "checkpoint-rollout-cycle": (576,),
         "checkpoint-rollout-flow": (575, 576),
         "checkpoint-buffer-demo": (),
         "checkpoint-buffer-isolated": (577,),
         "checkpoint-buffer-flow": (576, 577),
         "checkpoint-return-demo": (),
         "checkpoint-return-reuse": (578,),
         "checkpoint-return-flow": (576, 577, 578),
         "checkpoint-rollback-demo": (),
         "checkpoint-rollback-merge": (579,),
         "checkpoint-rollback-flow": (578, 579),
         "checkpoint-rent-demo": (),
         "checkpoint-rent-tie": (580,),
         "checkpoint-rent-flow": (579, 580),
         "checkpoint-blackout-demo": (),
         "checkpoint-blackout-pair": (581,),
         "checkpoint-blackout-flow": (580, 581),
         "checkpoint-tolerance-demo": (),
         "checkpoint-tolerance-boundary": (582,),
         "checkpoint-tolerance-flow": (581, 582),
         "checkpoint-harden-demo": (),
         "checkpoint-harden-empty": (583,),
         "checkpoint-harden-flow": (582, 583),
         "checkpoint-tariff-demo": (),
         "checkpoint-tariff-unavailable": (584,),
         "checkpoint-tariff-flow": (583, 584),
         "checkpoint-options-demo": (),
         "checkpoint-options-residue": (585,),
         "checkpoint-options-flow": (584, 585),
         "checkpoint-essential-demo": (),
         "checkpoint-essential-free": (586,),
         "checkpoint-essential-flow": (585, 586),
         "checkpoint-withdraw-demo": (),
         "checkpoint-withdraw-split": (587,),
         "checkpoint-withdraw-flow": (586, 587),
         "checkpoint-bundle-demo": (),
         "checkpoint-bundle-repeat": (588,),
         "checkpoint-bundle-flow": (587, 588),
         "checkpoint-frontier-demo": (),
         "checkpoint-frontier-overlap": (589,),
         "checkpoint-frontier-flow": (588, 589),
         "checkpoint-omission-demo": (),
         "checkpoint-omission-middle": (590,),
         "checkpoint-omission-flow": (589, 590),
         "checkpoint-witness-demo": (),
         "checkpoint-witness-overlap": (591,),
         "checkpoint-witness-flow": (590, 591),
         "checkpoint-recap-demo": (),
         "checkpoint-recap-gap": (592,),
         "checkpoint-recap-flow": (591, 592),
         "checkpoint-bisect-demo": (),
         "checkpoint-bisect-partial": (593,),
         "checkpoint-bisect-flow": (592, 593),
         "checkpoint-reprobe-demo": (),
         "checkpoint-reprobe-conflict": (594,),
         "checkpoint-reprobe-flow": (593, 594),
         "checkpoint-inflight-demo": (),
         "checkpoint-inflight-unknown": (595,),
         "checkpoint-inflight-flow": (594, 595),
         "checkpoint-cas-demo": (),
         "checkpoint-cas-replaced": (596,),
         "checkpoint-cas-flow": (595, 596),
         "checkpoint-ambiguous-demo": (),
         "checkpoint-ambiguous-peer": (597,),
         "checkpoint-ambiguous-flow": (596, 597),
         "checkpoint-corroborate-demo": (),
         "checkpoint-corroborate-duplicate": (598,),
         "checkpoint-corroborate-flow": (597, 598),
         "checkpoint-consensus-demo": (),
         "checkpoint-consensus-minority": (599,),
         "checkpoint-consensus-flow": (598, 599),
         "checkpoint-brief-demo": (),
         "checkpoint-brief-unknown": (600,),
         "checkpoint-brief-flow": (599, 600),
         "checkpoint-rebind-demo": (),
         "checkpoint-rebind-drift": (601,),
         "checkpoint-rebind-flow": (600, 601),
         "checkpoint-pages-demo": (),
         "checkpoint-pages-blocked": (602,),
         "checkpoint-pages-flow": (601, 602),
         "checkpoint-preflight-demo": (),
         "checkpoint-preflight-denied": (603,),
         "checkpoint-preflight-flow": (602, 603),
         "checkpoint-pagegap-demo": (),
         "checkpoint-pagegap-stale": (604,),
         "checkpoint-pagegap-flow": (603, 604),
         "checkpoint-impact-demo": (),
         "checkpoint-impact-shared": (605,),
         "checkpoint-impact-flow": (604, 605),
         "checkpoint-unlock-demo": (),
         "checkpoint-unlock-pair": (606,),
         "checkpoint-unlock-flow": (605, 606),
         "checkpoint-resilient-demo": (),
         "checkpoint-resilient-shared": (607,),
         "checkpoint-resilient-flow": (606, 607),
         "checkpoint-guarantee-demo": (),
         "checkpoint-guarantee-alternatives": (608,),
         "checkpoint-guarantee-flow": (607, 608),
         "checkpoint-faultset-demo": (),
         "checkpoint-faultset-greedy": (609,),
         "checkpoint-faultset-flow": (608, 609),
         "checkpoint-claimdeps-demo": (),
         "checkpoint-claimdeps-cycle": (610,),
         "checkpoint-claimdeps-flow": (609, 610),
         "checkpoint-claimscope-demo": (),
         "checkpoint-claimscope-remap": (611,),
         "checkpoint-claimscope-flow": (610, 611),
         "checkpoint-claimdiff-demo": (),
         "checkpoint-claimdiff-replace": (612,),
         "checkpoint-claimdiff-flow": (611, 612),
         "checkpoint-claimwaves-demo": (),
         "checkpoint-claimwaves-barrier": (613,),
         "checkpoint-claimwaves-flow": (612, 613),
         "checkpoint-claimrun-demo": (),
         "checkpoint-claimrun-duplicate": (614,),
         "checkpoint-claimrun-flow": (613, 614),
         "checkpoint-claimwhy-demo": (),
         "checkpoint-claimwhy-merge": (615,),
         "checkpoint-claimwhy-flow": (614, 615),
         "checkpoint-claimresume-demo": (),
         "checkpoint-claimresume-replay": (616,),
         "checkpoint-claimresume-flow": (615, 616),
         "checkpoint-claimstate-demo": (),
         "checkpoint-claimstate-skew": (617,),
         "checkpoint-claimstate-flow": (616, 617),
         "checkpoint-claimwindow-demo": (),
         "checkpoint-claimwindow-mixed": (618,),
         "checkpoint-claimwindow-flow": (617, 618),
         "checkpoint-claimclash-demo": (),
         "checkpoint-claimclash-order": (619,),
         "checkpoint-claimclash-flow": (618, 619),
         "checkpoint-claimrepair-demo": (),
         "checkpoint-claimrepair-shared": (620,),
         "checkpoint-claimrepair-flow": (619, 620),
         "checkpoint-claimgate-demo": (),
         "checkpoint-claimgate-neighbor": (621,),
         "checkpoint-claimgate-flow": (620, 621),
         "checkpoint-claimread-demo": (),
         "checkpoint-claimread-drift": (622,),
         "checkpoint-claimread-flow": (621, 622),
         "checkpoint-claimmerge-demo": (),
         "checkpoint-claimmerge-stale": (623,),
         "checkpoint-claimmerge-flow": (622, 623),
         "checkpoint-claimproof-demo": (),
         "checkpoint-claimproof-atomic": (624,),
         "checkpoint-claimproof-flow": (623, 624),
         "checkpoint-claimfresh-demo": (),
         "checkpoint-claimfresh-gap": (625,),
         "checkpoint-claimfresh-flow": (624, 625),
         "checkpoint-claimfinal-demo": (),
         "checkpoint-claimfinal-restricted": (626,),
         "checkpoint-claimfinal-flow": (623, 624, 625, 626)}


def checkpoint_edges():
    return (Dependency("report", 2, "analysis", 3),
            Dependency("analysis", 2, "tools", 4),
            Dependency("report", 1, "tools", 1))


def fetch_scene(policy, case):
    if case == "checkpoint-fetch-demo":
        return ("报告已落盘到第 3 条，只需恢复到第 2 条。它依赖分析第 3 条，分析只落盘了 1 条。",
                "分析第 2 条依赖工具第 4 条，工具已落盘 3 条。报告第 3 条另需工具第 8 条。",
                "归档只有工具前 4 条和分析前 4 条。能否恢复目标？最少要读取哪些记录？")
    plan = policy.plan_prefix_fetch
    if plan is None:
        raise ValueError("需要 LAB-422")
    durable = {"tools": 3, "analysis": 1, "report": 3}
    ceiling = {"tools": 4, "analysis": 4, "report": 3}
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    if plan(durable.copy(), ceiling.copy(), {"report": 3}, edges) is not None:
        raise ValueError("报告第 3 条所需的工具记录已超出归档范围")
    spans = plan(durable.copy(), ceiling.copy(), {"report": 2}, edges)
    if spans != (("analysis", 2, 3), ("tools", 4, 4)):
        raise ValueError("请检查分析前缀的间接依赖，避免多读无关后缀")
    lines = ("只需补读分析第 2 至 3 条和工具第 4 条。",)
    if case == "checkpoint-fetch-flow":
        if policy.consistent_prefixes is None:
            raise ValueError("需要 LAB-421")
        for stream, _, end in spans:
            durable[stream] = end
        if policy.consistent_prefixes(durable, edges) != {"tools": 4, "analysis": 3, "report": 2}:
            raise ValueError("补读后仍须隔离报告第 3 条")
        return (*lines, "目标报告已可恢复。第 3 条虽然在本地，仍缺少上游证据。")
    return lines


def gap_scene(policy, case):
    if case == "checkpoint-gap-demo":
        return ("报告第 2 条需要分析第 3 条。分析第 2 条需要工具第 4 条，归档只到工具第 3 条。",
                "报告第 3 条另需工具第 8 条。只恢复前两条报告时，应该引用哪几条依赖？")
    explain = policy.explain_prefix_gap
    if explain is None:
        raise ValueError("需要 LAB-423")
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    ceiling = {"tools": 3, "analysis": 4, "report": 3}
    target = {"report": 2}
    if case == "checkpoint-gap-flow":
        plan = policy.plan_prefix_fetch
        if plan is None:
            raise ValueError("需要 LAB-422")
        local = {"tools": 3, "analysis": 1, "report": 3}
        if plan(local, ceiling.copy(), target.copy(), edges) is not None:
            raise ValueError("工具第 4 条无法补齐，不能给出部分计划")
    chain = explain(ceiling.copy(), target, edges)
    if chain != (0, 1):
        raise ValueError("目标只要求报告前两条，请从分析前缀追到真正缺失的工具记录")
    if explain(ceiling.copy(), {"report": 3}, edges) != (3,):
        raise ValueError("扩大目标后，已有更短的直接阻断证据")
    if explain({**ceiling, "tools": 4}, {"report": 2}, edges) is not None:
        raise ValueError("归档补齐后，原目标已无缺口")
    return ("恢复前两条报告受阻。报告第 2 条需要分析前 3 条，其中第 2 条需要工具第 4 条。",
            "扩大目标到第 3 条后，可直接指出它需要工具第 8 条。")


def batch_scene(policy, case):
    if case == "checkpoint-batch-demo":
        return ("预算最多补读 3 条。恢复报告前两条需分析第 2、3 条和工具第 4 条。",
                "恢复分析前两条需分析第 2 条和工具第 4 条。报告第 3 条缺档。",
                "哪些目标能一起完成？若预算减到 2 条呢？")
    select = policy.select_recovery_targets
    if select is None:
        raise ValueError("需要 LAB-424")
    plans = {"report": (("analysis", 2, 3), ("tools", 4, 4)),
             "analysis": (("analysis", 2, 2), ("tools", 4, 4)),
             "latest": None, "preview": ()}
    if case == "checkpoint-batch-flow":
        plan = policy.plan_prefix_fetch
        if plan is None:
            raise ValueError("需要 LAB-422")
        local = {"tools": 3, "analysis": 1, "report": 3}
        cap = {"tools": 4, "analysis": 4, "report": 3}
        edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
        targets = {"report": {"report": 2}, "analysis": {"analysis": 2},
                   "latest": {"report": 3}, "preview": {"report": 1}}
        computed = {key: plan(local.copy(), cap.copy(), goal, edges) for key, goal in targets.items()}
        if computed != plans:
            raise ValueError("请先核对各目标的补读计划，区分缺档和本地可读")
        plans = computed
    values = {"report": 5, "analysis": 3, "latest": 20, "preview": 1}
    if select(plans.copy(), values.copy(), 3) != ("analysis", "preview", "report"):
        raise ValueError("同一条记录可以服务多个目标，只占一次预算")
    if select(plans.copy(), values.copy(), 2) != ("analysis", "preview"):
        raise ValueError("预算缩减后仍可保留本地预览和分析")
    return ("补读 3 条可同时恢复报告、分析和预览。预算减到 2 条仍能恢复分析和预览。",
            "最新报告缺档，增加预算也无法补齐。")


def replay_scene(policy, case):
    if case == "checkpoint-replay-demo":
        return ("已应用工具前 3 条、分析第 1 条。还需回放工具第 4 条、分析第 2 至 3 条、报告前 2 条。",
                "分析第 2 条等工具第 4 条。报告前两条分别等工具第 1 条、分析第 3 条。",
                "各流只在轮末共享进度。首轮能并行做哪些工作？分析两条能否放在同一轮？")
    schedule = policy.schedule_prefix_replay
    if schedule is None:
        raise ValueError("需要 LAB-425")
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    start = {"tools": 3, "analysis": 1, "report": 0}
    end = {"tools": 4, "analysis": 3, "report": 2}
    if case == "checkpoint-replay-flow":
        recover = policy.consistent_prefixes
        if recover is None:
            raise ValueError("需要 LAB-421")
        ready = recover({**end, "report": 3}, edges)
        if ready != end:
            raise ValueError("先隔离缺少工具第 8 条的报告后缀")
        end = ready
    rounds = schedule(start, end, edges)
    if rounds != ((("report", 1, 1), ("tools", 4, 4)),
                  (("analysis", 2, 3),), (("report", 2, 2),)):
        raise ValueError("检查轮初可见进度，每条流应连续处理到首个阻塞点")
    return ("首轮并行回放报告第 1 条和工具第 4 条。第二轮连续回放两条分析。",
            "第三轮回放报告第 2 条。回放只重建上下文，不重新调用工具。")


def seal_scene(policy, case):
    if case == "checkpoint-seal-demo":
        return ("首轮需回放报告第 1 条和工具第 4 条。报告已完成，工具任务已从尝试 1 切到尝试 2。",
                "尝试 1 的成功回执现在才到。能否推进任一条流的可见位置？")
    seal = policy.seal_replay_round
    if seal is None:
        raise ValueError("需要 LAB-426")
    start = {"tools": 3, "analysis": 1, "report": 0}
    spans = (("report", 1, 1), ("tools", 4, 4))
    if case == "checkpoint-seal-flow":
        schedule = policy.schedule_prefix_replay
        if schedule is None:
            raise ValueError("需要 LAB-425")
        end = {"tools": 4, "analysis": 3, "report": 2}
        rounds = schedule(start.copy(), end, checkpoint_edges())
        if not rounds or rounds[0] != spans:
            raise ValueError("首轮应并行回放工具和报告")
        spans = rounds[0]
    attempts = {"report": 1, "tools": 2}
    early = (("report", 1, 1, 1), ("tools", 1, 4, 4))
    if seal(start.copy(), spans, attempts.copy(), early) != ("wait", start):
        raise ValueError("旧尝试不能补位，等待期间所有流都应保留轮初位置")
    complete = (*early, ("tools", 2, 4, 4))
    if seal(start.copy(), spans, attempts.copy(), complete) != ("sealed", {**start, "tools": 4, "report": 1}):
        raise ValueError("本轮回执齐全后，工具与报告应一起推进")
    return ("迟到的旧回执未生效。工具尝试 2 完成后，报告和工具同时可见，分析位置不变。",)


def lease_scene(policy, case):
    if case == "checkpoint-lease-demo":
        return ("工具流本轮回放第 4 至 10 条。当前尝试已完成 4 至 5 和 9 至 10，6 至 8 已派发。",
                "派发租约在时刻 20 到期。时刻 19 没有可派发的任务，能提交整轮吗？")
    pending = policy.pending_replay_spans
    if pending is None:
        raise ValueError("需要 LAB-427")
    spans = (("tools", 4, 10),)
    attempts = {"tools": 2}
    receipts = (("tools", 2, 4, 5), ("tools", 2, 9, 10), ("tools", 1, 6, 8))
    leases = (("tools", 2, 6, 8, 20),)
    if pending(spans, attempts.copy(), receipts, leases, 19) != ():
        raise ValueError("租约有效时不要重复派发")
    missing = pending(spans, attempts.copy(), receipts, leases, 20)
    if missing != (("tools", 6, 8),):
        raise ValueError("租约到期立即释放，旧尝试的回执不能补位")
    if case == "checkpoint-lease-flow":
        seal = policy.seal_replay_round
        if seal is None:
            raise ValueError("需要 LAB-426")
        start = {"tools": 3}
        if seal(start.copy(), spans, attempts.copy(), receipts) != ("wait", start):
            raise ValueError("已派发不代表已完成")
        finished = tuple((key, attempts[key], low, high) for key, low, high in missing)
        if seal(start.copy(), spans, attempts.copy(), receipts + finished) != ("sealed", {"tools": 10}):
            raise ValueError("补齐当前尝试的回执后才能提交整轮")
        return ("时刻 19 无需派发，整轮仍等待。时刻 20 重新派发 6 至 8，收到成功回执后推进到 10。",)
    return ("时刻 19 无需派发。时刻 20 租约到期，只补派第 6 至 8 条。",)


def wake_scene(policy, case):
    if case == "checkpoint-wake-demo":
        return ("当前时刻 10，工具流第 1 至 8 条中前两条已完成。第 3 至 8 条的租约在 12 到期。",
                "第 3 至 5 条另有租约到 20，第 6 至 8 条另有租约到 16。最早何时有任务可补派？")
    wake = policy.next_replay_wakeup
    if wake is None:
        raise ValueError("需要 LAB-428")
    spans = (("tools", 1, 8),)
    receipts = (("tools", 2, 1, 2),)
    leases = (("tools", 2, 3, 8, 12), ("tools", 2, 3, 5, 20),
              ("tools", 2, 6, 8, 16), ("tools", 1, 1, 8, 30))
    args = (spans, {"tools": 2}, receipts, leases)
    when = wake(*args, 10)
    if when != 16:
        raise ValueError("时刻 12 仍有其他租约覆盖，请逐段检查最后到期的有效租约")
    if case == "checkpoint-wake-flow":
        pending = policy.pending_replay_spans
        if pending is None:
            raise ValueError("需要 LAB-427")
        if pending(*args, when - 1) != () or pending(*args, when) != (("tools", 6, 8),):
            raise ValueError("请核对唤醒前一刻和到期时刻的待派发区间")
    updated = (*receipts, ("tools", 2, 6, 8))
    if wake(spans, {"tools": 2}, updated, leases, 11) != 20:
        raise ValueError("新回执已覆盖第 6 至 8 条，应重新计算定时器")
    return ("原定时器应设在 16。若时刻 11 收到第 6 至 8 条的成功回执，则改到 20。",)


def timer_scene(policy, case):
    if case == "checkpoint-timer-demo":
        return ("第 7 代定时器原定时刻 16 到期，随后第 8 代改到 20，第 9 代又改回 16。",
                "时刻 16 收到第 7 代回调和两份第 9 代回调。哪些回调可以唤醒调度器？")
    consume = policy.filter_replay_timers
    if consume is None:
        raise ValueError("需要 LAB-429")
    old, later = 16, 20
    if case == "checkpoint-timer-flow":
        wake = policy.next_replay_wakeup
        if wake is None:
            raise ValueError("需要 LAB-428")
        spans = (("tools", 3, 8),)
        leases = (("tools", 2, 3, 5, 20), ("tools", 2, 6, 8, 16))
        old = wake(spans, {"tools": 2}, (), leases, 10)
        later = wake(spans, {"tools": 2}, (("tools", 2, 6, 8),), leases, 11)
        if (old, later) != (16, 20):
            raise ValueError("先核对成功回执改变的唤醒时间")
    events = (("set", 8, later), ("set", 9, old), ("fire", 7, old),
              ("fire", 9, old), ("fire", 9, old))
    result = consume(7, old, events)
    if result != (9, None, (3,)):
        raise ValueError("到期时间相同仍要核对代号，重复回调只能消费一次")
    generation, due, _ = result
    tail = (("set", 9, old), ("fire", 9, later), ("fire", 8, later))
    if consume(generation, due, tail) != (9, None, ()):
        raise ValueError("恢复后不能让已消费的定时器重新生效")
    return ("只有下标 3 的回调触发一次。保存第 9 代的消费状态后，迟到回调全部失效。",)


def action_scene(policy, case):
    if case == "checkpoint-action-demo":
        return ("工具第 6 至 8 条租约在时刻 16 到期。回调已入队，此时成功回执也到了。",
                "若回执先处理，调度器还需要补派吗？若只收到第 6 条的回执呢？")
    decide = policy.decide_replay_action
    if decide is None:
        raise ValueError("需要 LAB-430")
    flow = case == "checkpoint-action-flow"
    start = {"tools": 5}
    spans = (("tools", 6, 8),)
    leases = (("tools", 2, 6, 8, 16),)
    now = 16
    if flow:
        if None in (policy.seal_replay_round, policy.pending_replay_spans,
                    policy.next_replay_wakeup, policy.filter_replay_timers):
            raise ValueError("需要 LAB-426 至 LAB-429")
        due = policy.next_replay_wakeup(spans, {"tools": 2}, (), leases, 10)
        if due != 16:
            raise ValueError("LAB-428 请复核初次唤醒时刻")
        events = (("fire", 4, 16), ("fire", 5, 16), ("fire", 5, 17))
        timer = policy.filter_replay_timers(5, due, events)
        if timer != (5, None, (1,)):
            raise ValueError("LAB-429 只应接受一次当前代号的回调")
        now = events[timer[2][0]][2]
    for last, expected, action in (
        (8, ("sealed", (), None), ("commit", ())),
        (6, ("wait", (("tools", 7, 8),), 16), ("dispatch", (("tools", 7, 8),))),
    ):
        snapshot = expected
        if flow:
            receipts = (("tools", 2, 6, last),)
            sealed = policy.seal_replay_round(start.copy(), spans, {"tools": 2}, receipts)
            if sealed != (expected[0], {"tools": 8 if last == 8 else 5}):
                raise ValueError("LAB-426 请根据最新回执复核可见位置")
            args = (spans, {"tools": 2}, receipts, leases, now)
            snapshot = (sealed[0], policy.pending_replay_spans(*args), policy.next_replay_wakeup(*args))
            if snapshot != expected:
                raise ValueError("LAB-427、428 的补派范围或时间与最新回执不一致")
        if decide(now, *snapshot) != action:
            raise ValueError("回调只负责唤醒，行动要以最新快照为准")
    if decide(now, "sealed", spans, now) != ("refresh", ()):
        raise ValueError("结论互相矛盾时，先刷新快照")
    return ("回执齐全时只提交进度。仅第 6 条完成时只补派第 7 至 8 条。",
            "若同时收到已完成和待派发两个判断，先刷新快照。演练没有执行真实派发。")


def snapshot_scene(policy, case):
    if case == "checkpoint-snapshot-demo":
        return ("时刻 16，版本 8 的回执检查返回 wait，待派发区间为工具第 7 至 8 条。",
                "唤醒时间也是 16，但来自版本 7。三项内容看似一致，能直接补派吗？")
    assemble = policy.assemble_replay_snapshot
    if assemble is None:
        raise ValueError("需要 LAB-431")
    pending = (("tools", 7, 8),)
    rows = ((7, "status", "wait"), (7, "pending", pending), (7, "wake", 16),
            (8, "pending", pending), (8, "status", "wait"))
    if assemble(8, rows) != ("incomplete", None):
        raise ValueError("版本 7 虽然齐全，也不能补版本 8 缺少的字段")
    status, payload = assemble(8, (*rows, (8, "wake", 16)))
    if (status, payload) != ("ready", ("wait", pending, 16)):
        raise ValueError("当前版本的三项结果已到齐，请按决策器参数顺序组装")
    if case == "checkpoint-snapshot-flow":
        decide = policy.decide_replay_action
        if decide is None:
            raise ValueError("需要 LAB-430")
        if decide(16, *payload) != ("dispatch", pending):
            raise ValueError("同版本结果仍需检查内容是否一致")
        conflicted = (*rows, (8, "wake", 16), (8, "wake", 20))
        if assemble(8, conflicted) != ("conflict", None):
            raise ValueError("不能用最后到达的时间覆盖同版本冲突")
        return ("完整批次可补派工具第 7 至 8 条。另一批存在同版本冲突，禁止交给决策器。",)
    return ("旧版时间无法补位。收到版本 8 的唤醒时间后才具备决策输入。",)


def reserve_scene(policy, case):
    if case == "checkpoint-reserve-demo":
        return ("两个调度器都读到版本 8，准备补派工具第 7 至 8 条。请求 A 先登记成功，但响应丢失。",
                "随后请求 B 也来登记，A 又重试一次。哪些请求能新增派发记录？")
    reserve = policy.reserve_replay_dispatch
    if reserve is None:
        raise ValueError("需要 LAB-432")
    work = (("tools", 7, 8),)
    if case == "checkpoint-reserve-flow":
        assemble, decide = policy.assemble_replay_snapshot, policy.decide_replay_action
        if assemble is None or decide is None:
            raise ValueError("需要 LAB-430 和 LAB-431")
        rows = ((8, "pending", work), (8, "status", "wait"), (8, "wake", 16))
        snapshot = assemble(8, rows)
        if snapshot != ("ready", ("wait", work, 16)):
            raise ValueError("先核对完整的第 8 版快照")
        decision = decide(16, *snapshot[1])
        if decision != ("dispatch", work):
            raise ValueError("当前应派发工具第 7 至 8 条")
        work = decision[1]
    request = ("A", 8, work)
    result = reserve(8, work, {}, request)
    if result != ("reserved", 9, {"A": (8, work)}):
        raise ValueError("首次登记必须同时更新版本和请求记录")
    _, version, ledger = result
    for proposal, expected in ((("B", 8, work), "stale"), (request, "duplicate"),
                               (("A", 8, (("tools", 7, 7),)), "conflict")):
        if reserve(version, (), ledger.copy(), proposal) != (expected, 9, {"A": (8, work)}):
            raise ValueError("核对请求身份和原始参数，再区分旧版本竞争与重试")
    return ("只有 A 首次登记推进到版本 9。B 需要刷新快照，A 的原样重试不会新增派发。",)


def outbox_scene(policy, case):
    if case == "checkpoint-outbox-demo":
        return ("请求 A 登记了分析和工具两段，只有分析收到队列确认。随后 B 登记了报告和工具两段。",
                "重启后每条流只允许补投最早未确认的一段。B 的报告是否要等 A 的工具？")
    recover = policy.recover_replay_outbox
    if recover is None:
        raise ValueError("需要 LAB-433")
    first = (("analysis", 2, 3), ("tools", 7, 8))
    second = (("report", 1, 1), ("tools", 9, 10))
    ledger = {"A": (8, first), "B": (9, second)}
    if case == "checkpoint-outbox-flow":
        reserve = policy.reserve_replay_dispatch
        if reserve is None:
            raise ValueError("需要 LAB-432")
        saved = reserve(9, second, {"A": (8, first)}, ("B", 9, second))
        if saved != ("reserved", 10, ledger):
            raise ValueError("请检查请求 B 是否与已有登记一起保留")
        ledger = saved[2]
    ack = ("A", 8, 0)
    batch = recover(ledger.copy(), (ack, ack), 3)
    if batch != (("A", 8, 1), ("B", 9, 0)):
        raise ValueError("按流隔离阻塞，保留登记时的原始段下标")
    if recover(ledger.copy(), (ack, *batch), 3) != (("B", 9, 1),):
        raise ValueError("收到 A 的工具段确认后，应解除 B 的工具段阻塞")
    return ("首批可补投 A 的工具段和 B 的报告段。两段确认后，只剩 B 的工具段。",
            "演练只生成消息标识，队列确认不代表回放完成。")


def delivery_scene(policy, case):
    if case == "checkpoint-delivery-demo":
        return ("工具日志已应用到 6。A 带来 7–8，提交后确认丢失，队列再次送达 A。",
                "随后请求 B 带来 8–10。如果只按消息编号去重，哪个位置会重复计入？")
    consume = policy.apply_replay_delivery
    if consume is None:
        raise ValueError("需要 LAB-434")
    a, b = ("A", 8, 0), ("B", 9, 0)
    batch = (a, b)
    if case == "checkpoint-delivery-flow":
        recover = policy.recover_replay_outbox
        if recover is None:
            raise ValueError("需要 LAB-433")
        ledger = {"A": (8, (("tools", 7, 8),)), "B": (9, (("tools", 8, 10),))}
        first = recover(ledger.copy(), (), 2)
        if first != (a,):
            raise ValueError("首批只允许投递 A")
        batch = first + recover(ledger.copy(), first, 2)
        if batch != (a, b):
            raise ValueError("A 入队后应能投递 B")
    first_id, next_id = batch
    saved = {a: (7, 8)}
    cursor, seen = 6, {}
    for message, span, expected in (
        (first_id, (7, 8), ("applied", 8, saved, (7, 8))),
        (first_id, (7, 8), ("duplicate", 8, saved, None)),
        (next_id, (8, 10), ("applied", 10, {**saved, b: (8, 10)}, (9, 10))),
    ):
        result = consume(cursor, seen.copy(), message, span)
        if result != expected:
            raise ValueError("核对原始区间和新增后缀，重投不能重复应用")
        _, cursor, seen, _ = result
    return ("A 应用 7–8，确认丢失后重投未产生新观察。B 只应用 9–10。",)


def commit_scene(policy, case):
    if case == "checkpoint-commit-demo":
        return ("游标为 6。A 计划应用 7–8，B 计划应用 7–10。A 先提交，C 又登记了已覆盖的 2–3。",
                "B 重算时需要保留哪些回执？若 C 在重算后才提交，会改变 B 的后缀吗？")
    commit = policy.commit_replay_delivery
    if commit is None:
        raise ValueError("需要 LAB-435")
    a, b, c = ("A", 8, 0), ("B", 9, 0), ("C", 10, 0)
    saved = {a: (7, 8)}
    merged = {**saved, c: (2, 3)}
    span = (7, 10)

    def plan(cursor, seen, suffix):
        if case == "checkpoint-commit-flow":
            consume = policy.apply_replay_delivery
            if consume is None:
                raise ValueError("需要 LAB-434")
            proposal = consume(cursor, seen.copy(), b, span)
            if proposal != ("applied", 10, {**seen, b: span}, suffix):
                raise ValueError("根据读到的游标计算 B 的后缀")
            return b, span, proposal[3]
        return b, span, suffix

    old = plan(6, {}, (7, 10))
    rejected = commit(8, saved.copy(), old)
    if rejected != ("retry", 8, saved, None):
        raise ValueError("A 已提交，B 的旧计划不能获准写入")
    fresh = plan(rejected[1], rejected[2], (9, 10))
    current = commit(8, saved.copy(), (c, (2, 3), None))
    if current != ("committed", 8, merged, None):
        raise ValueError("C 只登记回执，游标不变")
    result = commit(current[1], current[2], fresh)
    if result != ("committed", 10, {**merged, b: span}, (9, 10)):
        raise ValueError("B 应保留 C 的回执并仅应用重算后的后缀")
    return ("A 先提交，B 重算后 C 插入回执。B 最终应用 9–10，三条回执均保留。",)


def fence_scene(policy, case):
    if case == "checkpoint-fence-demo":
        return ("消费者在第 4 代、游标 6 时暂停。另一消费者应用 5–10 的新增部分，随后系统恢复到 6。",
                "旧计划的起点仍是 7。只检查游标会放行谁？原区间 5–10 的回执还能保留吗？")
    fence = policy.fence_replay_restore
    if fence is None:
        raise ValueError("需要 LAB-436")
    a, b = ("A", 2, 0), ("B", 3, 0)
    kept = {a: (1, 6)}
    full = {**kept, b: (5, 10)}
    restored = fence(4, 10, full.copy(), 4, 6)
    if restored != ("restored", 5, 6, kept):
        raise ValueError("恢复应推进代号并移除跨界回执")
    epoch, cursor, seen = restored[1:]
    if fence(epoch, cursor, seen.copy(), 4, None) != ("fenced", 5, 6, kept):
        raise ValueError("游标相同也不能放行旧代计划")
    fresh = fence(epoch, cursor, seen.copy(), epoch, None)
    if fresh != ("allow", 5, 6, kept):
        raise ValueError("同代计划应进入提交检查")
    trace = ("游标恢复到 6。第 4 代计划被拒绝，第 5 代计划可进入提交检查。",)
    if case == "checkpoint-fence-flow":
        commit = policy.commit_replay_delivery
        if commit is None:
            raise ValueError("需要 LAB-435")
        result = commit(fresh[2], fresh[3], (b, (5, 10), (7, 10)))
        if result != ("committed", 10, full, (7, 10)):
            raise ValueError("重投应只应用 7–10 并登记原区间")
        trace += ("新计划应用 7–10，按原区间 5–10 登记回执。",)
    return trace


def publish_scene(policy, case):
    if case == "checkpoint-publish-demo":
        return ("报告第 2 条依赖分析第 3 条，分析第 2 条依赖工具第 4 条。工具准备回退到 3。",
                "如果只切换工具流，哪些内容失去依据？准备期间新增一条回执又会怎样？")
    publish = policy.publish_replay_restore
    if publish is None:
        raise ValueError("需要 LAB-437")
    edges = checkpoint_edges()
    base = {"tools": (4, 5, {}), "analysis": (1, 3, {}), "report": (2, 2, {})}
    unsafe = {"tools": ("restored", 5, 3, {}), "analysis": ("restored", 2, 3, {}),
              "report": ("restored", 3, 2, {})}
    if publish(base.copy(), base, unsafe, edges) != ("broken", base):
        raise ValueError("单流恢复成功仍须检查候选之间的依赖")
    ready = {"tools": ("restored", 5, 3, {}), "analysis": ("restored", 2, 1, {}),
             "report": ("restored", 3, 1, {})}
    if case == "checkpoint-publish-flow":
        prefixes, fence = policy.consistent_prefixes, policy.fence_replay_restore
        if prefixes is None or fence is None:
            raise ValueError("需要 LAB-421 和 LAB-436")
        targets = prefixes({"tools": 3, "analysis": 3, "report": 2}, edges)
        if targets != {"tools": 3, "analysis": 1, "report": 1}:
            raise ValueError("请沿工具、分析、报告的依赖逐层回退")
        batch = {name: fence(epoch, cursor, seen.copy(), epoch, targets[name])
                 for name, (epoch, cursor, seen) in base.items()}
        if batch != ready:
            raise ValueError("核对各流独立的恢复代号")
        ready = batch
    raced = {**base, "report": (2, 2, {("R", 1, 0): (1, 1)})}
    if publish(raced, base, ready, edges) != ("stale", raced):
        raise ValueError("不能覆盖准备期间新增的回执")
    expected = {"tools": (5, 3, {}), "analysis": (2, 1, {}), "report": (3, 1, {})}
    if publish(base.copy(), base, ready, edges) != ("published", expected):
        raise ValueError("无竞争时应整体发布三个候选")
    return ("依赖断裂和新增回执都阻止了发布。独立的无竞争分支一次切换到工具 3、分析 1、报告 1。",)


def receipt_scene(policy, case):
    if case == "checkpoint-receipt-demo":
        return ("恢复 12 的响应丢失。副本已清理到 8，连续封账到 11，却提前收到了 13 的回执。",
                "查询 8、10、12 都没有回执。哪个序号可以确定未发布？")
    resolve = policy.resolve_restore_receipt
    if resolve is None:
        raise ValueError("需要 LAB-438")
    targets = {"tools": 3, "analysis": 1, "report": 1}
    result = {"tools": (5, 3), "analysis": (2, 1), "report": (3, 1)}
    if case == "checkpoint-receipt-flow":
        publish = policy.publish_replay_restore
        if publish is None:
            raise ValueError("需要 LAB-437")
        base = {"tools": (4, 5, {}), "analysis": (1, 3, {}), "report": (2, 2, {})}
        ready = {name: ("restored", epoch, cursor, {}) for name, (epoch, cursor) in result.items()}
        status, visible = publish(base.copy(), base, ready, checkpoint_edges())
        if status != "published" or visible != {name: state[1:] for name, state in ready.items()}:
            raise ValueError("只有成功发布的快照才有成功回执")
        result = {name: state[:2] for name, state in visible.items()}
    later = {"tools": (6, 3), "analysis": (3, 1), "report": (4, 1)}
    replica = {13: (targets, later)}
    for sequence, expected in ((8, "expired"), (10, "unpublished"), (12, "pending")):
        if resolve(8, 11, replica.copy(), sequence, targets.copy()) != (expected, None):
            raise ValueError("根据清理位置和连续封账位置判断缺失回执")
    replica[12] = (targets, result)
    if resolve(8, 13, replica.copy(), 12, targets.copy()) != ("confirmed", result):
        raise ValueError("目标相同也要返回 12 当时的代号")
    if resolve(12, 13, replica.copy(), 12, targets.copy()) != ("expired", None):
        raise ValueError("清理后不能使用缓存中的旧回执")
    return ("只有 10 能确定未发布。12 先等待同步，再确认工具流第 5 代，清理后无法再确认。",)


def watermark_scene(policy, case):
    if case == "checkpoint-watermark-demo":
        return ("副本可查到 11。收到封账通知 13–15，已写入 12–14。请求 13 的回执已可见。",
                "补到封账通知 12 后，可以查到哪里？还要等哪一路才能查到 15？")
    advance = policy.advance_restore_watermark
    if advance is None:
        raise ValueError("需要 LAB-439")
    resolve = policy.resolve_restore_receipt
    if case == "checkpoint-watermark-flow" and resolve is None:
        raise ValueError("需要 LAB-438")
    targets, result = {"tools": 3}, {"tools": (6, 3)}
    bound, sealed, applied = 11, (), ()
    batches = (
        (((13, 15),), ((12, 14),), (11, ((13, 15),), ((12, 14),)), ("pending", None)),
        (((12, 12),), (), (14, ((15, 15),), ()), ("confirmed", result)),
        ((), ((15, 15),), (15, (), ()), ("confirmed", result)),
    )
    trace = []
    for notices, writes, expected, answer in batches:
        state = advance(bound, sealed + notices, applied + writes)
        if state != expected:
            raise ValueError("请检查两路的连续前缀和缺口之后的剩余区间")
        bound, sealed, applied = state
        line = f"可查到 {bound}，剩余封账区间 {sealed}，剩余写入区间 {applied}"
        if case == "checkpoint-watermark-flow":
            reply = resolve(8, bound, {13: (targets, result)}, 13, targets.copy())
            if reply != answer:
                raise ValueError("用本批更新后的连续上界查询 13")
            line += f"，请求 13 返回 {reply[0]}"
        trace.append(line)
    return tuple(trace)


def refill_scene(policy, case):
    if case == "checkpoint-refill-demo":
        return ("可查到 10，窗口只留 11–16。封账已到 12–13 和 15–20，写入已有 11–12 和 15–16。",
                "每路每补一条花费 1。预算从 3 增至 4 时，序号 14 后的缓存能帮上什么忙？")
    plan = policy.plan_restore_refill
    if plan is None:
        raise ValueError("需要 LAB-440")
    sealed = ((12, 13), (15, 20))
    applied = ((11, 12), (15, 16))
    kept = ((12, 13), (15, 16))
    trace = []
    for budget, missing, expected in (
        (3, (((11, 11),), ((13, 13),)), (13, ((15, 16),), ((15, 16),))),
        (4, (((11, 11), (14, 14)), ((13, 14),)), (16, (), ())),
    ):
        batch = plan(10, sealed, applied, 6, budget)
        if batch != (kept, applied, *missing):
            raise ValueError("检查窗口裁剪和两路同时缺失时的预算")
        left, right, fetch_left, fetch_right = batch
        line = f"预算 {budget}，请求封账 {fetch_left}，请求写入 {fetch_right}"
        if case == "checkpoint-refill-flow":
            advance = policy.advance_restore_watermark
            if advance is None:
                raise ValueError("需要 LAB-439")
            state = advance(10, left + fetch_left, right + fetch_right)
            if state != expected:
                raise ValueError("全部请求返回后，只能使用窗口内的缓存和本批补取结果")
            line += f"，可查到 {state[0]}"
        trace.append(line)
    return tuple(trace)


def credit_scene(policy, case):
    if case == "checkpoint-credit-demo":
        return ("序号 11 两路都缺。空桶每 5 秒补一枚，最多存两枚。调度器在第 3、6、10 秒醒来。",
                "提前醒来会改变最早可补取的时刻吗？若桶只能存一枚，继续等待有用吗？")
    schedule = policy.schedule_restore_credit
    if schedule is None:
        raise ValueError("需要 LAB-441")
    state = (0, 0, 0)
    if schedule(state, 6, 5, 1, 2) != ("blocked", (6, 1, 0), None):
        raise ValueError("容量不足时不能安排无效唤醒")
    trace = ["容量为 1 时无法补齐双路缺口。改用容量为 2 的空桶重新演练。"]
    for now, expected in ((3, ("wait", (3, 0, 3), 10)),
                          (6, ("wait", (6, 1, 1), 10)),
                          (10, ("ready", (10, 0, 0), None))):
        decision = schedule(state, now, 5, 2, 2)
        if decision != expected:
            raise ValueError("检查提前唤醒时的累计时长和一次性扣费")
        status, state, wake = decision
        if status == "wait":
            trace.append(f"第 {now} 秒余额 {state[1]}，预计第 {wake} 秒可补取。")
            continue
        trace.append(f"第 {now} 秒扣除两枚令牌。")
        if case == "checkpoint-credit-flow":
            plan, advance = policy.plan_restore_refill, policy.advance_restore_watermark
            if plan is None or advance is None:
                raise ValueError("需要 LAB-439 和 LAB-440")
            tail = ((12, 13),)
            batch = plan(10, tail, tail, 3, 2)
            if batch != (tail, tail, ((11, 11),), ((11, 11),)):
                raise ValueError("本次预算只补取序号 11 的两路通知")
            left, right, fetch_left, fetch_right = batch
            result = advance(10, left + fetch_left, right + fetch_right)
            if result != (13, (), ()):
                raise ValueError("补齐后应利用已缓存的 12–13")
            trace.append(f"补取完成，可查到 {result[0]}。")
    return tuple(trace)


def share_scene(policy, case):
    if case == "checkpoint-share-demo":
        return ("A 需要两枚令牌，B 和 C 各需一枚。桶里有一枚，每 5 秒增加一枚，容量为两枚。",
                "若 B 先走，第 5 秒还让 C 先走会怎样？试算 A 的等待时间会扣费吗？")
    share = policy.share_restore_credit
    if share is None:
        raise ValueError("需要 LAB-442")
    schedule = policy.schedule_restore_credit
    if case == "checkpoint-share-flow" and schedule is None:
        raise ValueError("需要 LAB-441")
    a, b, c = ("A", 2), ("B", 1), ("C", 1)
    queue, protected, state = (a, b, c), None, (0, 1, 0)
    trace = []
    for now, expected in ((0, ("B", (a, c), "A")), (5, (None, (a, c), "A")),
                          (10, ("A", (c,), None))):
        paid = ("ready", (now, 0, 0), None)
        trials = {1: ("ready", (10, 1, 0), None) if now == 10 else paid,
                  2: paid if now == 10 else ("wait", (now, 1, 0), now + 5)}
        calls = set()

        def probe(cost):
            if cost in calls or cost not in trials:
                raise ValueError("每种合法费用只需试算一次")
            calls.add(cost)
            if case == "checkpoint-share-flow":
                return schedule(state, now, 5, 2, cost)
            return trials[cost]

        chosen, queue, protected, decision = share(queue, protected, probe)
        if (chosen, queue, protected) != expected or decision != (trials[2] if now == 5 else paid):
            raise ValueError("核对队首保护和最终生效的试算结果")
        _, state, wake = decision
        trace.append(f"第 {now} 秒放行 {chosen}" if chosen else f"保留令牌，等到第 {wake} 秒")
    return tuple(trace)


@contextmanager
def grant_store():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "grant.db"
        with closing(sqlite3.connect(path, timeout=0)) as first, closing(
                sqlite3.connect(path, timeout=0)) as second:
            first.execute("CREATE TABLE bucket(id INTEGER PRIMARY KEY, revision INTEGER, payload TEXT)")
            first.execute("CREATE TABLE grants(revision INTEGER PRIMARY KEY, replica TEXT NOT NULL)")
            first.execute("CREATE TABLE grant_acks(revision INTEGER NOT NULL, replica TEXT NOT NULL, "
                          "PRIMARY KEY(revision, replica))")
            first.execute("CREATE TABLE grant_claims(revision INTEGER PRIMARY KEY, owner TEXT NOT NULL, "
                          "generation INTEGER NOT NULL, expires INTEGER NOT NULL)")
            first.execute("CREATE TABLE grant_proofs(revision INTEGER PRIMARY KEY, owner TEXT NOT NULL, "
                          "generation INTEGER NOT NULL, receipt TEXT NOT NULL)")
            initial = ((("A", 2), ("B", 1)), None, (0, 1, 0))
            first.execute("INSERT INTO bucket VALUES (1, 7, ?)", (json.dumps(initial),))
            first.commit()
            yield first, second


def grant_snapshot(db):
    bucket = db.execute("SELECT revision, payload FROM bucket WHERE id=1").fetchone()
    grants = tuple(db.execute("SELECT revision, replica FROM grants ORDER BY revision"))
    return bucket, grants


def grant_scene(policy, case):
    if case == "checkpoint-grant-demo":
        return ("两个调度器都读到版本 7。甲持有写锁，乙尝试写入。随后甲提交版本 8，乙用原计划再试。",
                "两次失败中，哪次必须丢弃旧试算结果？")
    commit = policy.commit_restore_grant
    if commit is None:
        raise ValueError("需要 LAB-443")
    with grant_store() as (first, second):
        before = grant_snapshot(first)
        revision, raw = before[0]
        chosen, queue, protected, paid = "B", (("A", 2),), "A", ("ready", (0, 0, 0), None)
        if case == "checkpoint-grant-flow":
            share = policy.share_restore_credit
            if share is None:
                raise ValueError("需要 LAB-442")
            entries, guard, _ = json.loads(raw)
            trials = {1: paid, 2: ("wait", (0, 1, 0), 5)}
            proposal = share(tuple(map(tuple, entries)), guard, trials.__getitem__)
            if proposal != (chosen, queue, protected, paid):
                raise ValueError("先核对队首保护和选中副本")
            chosen, queue, protected, paid = proposal
        args = (revision, chosen, json.dumps((queue, protected, paid[1])))
        first.execute("BEGIN IMMEDIATE")
        try:
            if commit(second, *args) != "busy" or second.in_transaction:
                raise ValueError("锁被占用时应结束本次尝试")
        finally:
            first.rollback()
        if grant_snapshot(second) != before or commit(first, *args) != "granted":
            raise ValueError("释放测试锁后应能提交一次")
        if first.in_transaction or commit(second, *args) != "stale" or second.in_transaction:
            raise ValueError("旧版本不能再次发放额度")
        if grant_snapshot(first) != ((8, args[2]), ((8, chosen),)):
            raise ValueError("桶和唯一凭证必须一起提交")
    return ("乙先遇到 busy。释放测试锁后甲提交版本 8，乙再试得到 stale。B 只有一张凭证。",)


def stage_blocked_grant(db, reader, revision, replica):
    db.execute("PRAGMA journal_mode=DELETE")
    reader.execute("BEGIN")
    grant_snapshot(reader)
    db.execute("BEGIN IMMEDIATE")
    db.execute("UPDATE bucket SET revision=?, payload=? WHERE id=1", (revision, f"state-{revision}"))
    db.execute("INSERT INTO grants VALUES (?, ?)", (revision, replica))


def finish_scene(policy, case):
    if case == "checkpoint-finish-demo":
        return ("读者保留版本 8 的快照。写者已在事务内更新到版本 9，首次提交遇到 SQLITE_BUSY。",
                "读者释放锁后，写者应重新扣费还是只重试提交？若一直不释放呢？")
    finish = policy.finish_restore_grant
    if finish is None:
        raise ValueError("需要 LAB-444")
    with grant_store() as (db, reader):
        if case == "checkpoint-finish-flow":
            commit = policy.commit_restore_grant
            if commit is None or commit(db, 7, "B", "state-8") != "granted":
                raise ValueError("请先用 LAB-443 提交 B 的凭证")
        else:
            with db:
                db.execute("UPDATE bucket SET revision=8, payload='state-8'")
                db.execute("INSERT INTO grants VALUES (8, 'B')")
        before = ((8, "state-8"), ((8, "B"),))
        if grant_snapshot(reader) != before:
            raise ValueError("读者应能看到已提交的版本 8")
        stage_blocked_grant(db, reader, 9, "A")
        calls = []

        def release(attempt):
            if not db.in_transaction or grant_snapshot(reader) != before:
                raise ValueError("等待期间应保留写事务与旧快照")
            calls.append(attempt)
            reader.rollback()

        changes = db.total_changes
        outcome = finish(db, 1, release)
        if outcome != "committed" or calls != [1] or db.in_transaction or db.total_changes != changes:
            raise ValueError("只允许重试提交，不能重放写入")
        if grant_snapshot(reader) != ((9, "state-9"), ((8, "B"), (9, "A"))):
            raise ValueError("两个凭证都应可见")
    return ("读者等待期间只看见版本 8。释放读锁后提交成功，版本 9 的凭证只写入一次。",)


def scan_scene(policy, case):
    if case == "checkpoint-scan-demo":
        return ("重启后读到凭证 8 和 9，本轮上界是 9。第一页只取 8，随后 8 收到确认，10 刚写入。",
                "第二页若跳过一行会漏掉谁？凭证 10 应在哪一轮出现？")
    scan = policy.scan_pending_grants
    if scan is None:
        raise ValueError("需要 LAB-445")
    with grant_store() as (writer, reader):
        with writer:
            writer.execute("UPDATE bucket SET revision=8, payload='state-8'")
            writer.execute("INSERT INTO grants VALUES (8, 'B')")
        if case == "checkpoint-scan-flow":
            finish = policy.finish_restore_grant
            if finish is None:
                raise ValueError("需要 LAB-444")
            stage_blocked_grant(writer, reader, 9, "A")
            if finish(writer, 1, lambda attempt: reader.rollback()) != "committed":
                raise ValueError("凭证 9 应在重启前完成提交")
        else:
            with writer:
                writer.execute("UPDATE bucket SET revision=9, payload='state-9'")
                writer.execute("INSERT INTO grants VALUES (9, 'A')")
        ceiling = grant_snapshot(reader)[0][0]
        page, cursor = scan(reader, 0, ceiling, 1)
        if (page, cursor) != (((8, "B"),), 8):
            raise ValueError("首页应留下最后返回的版本作为游标")
        with writer:
            writer.execute("INSERT INTO grant_acks VALUES (8, 'B')")
            writer.execute("UPDATE bucket SET revision=10, payload='state-10'")
            writer.execute("INSERT INTO grants VALUES (10, 'C')")
        if scan(reader, cursor, ceiling, 1) != (((9, "A"),), None):
            raise ValueError("页间确认不能导致漏读，新增凭证留给下轮")
        if scan(reader, 0, 10, 2) != (((9, "A"), (10, "C")), None):
            raise ValueError("扫描不等于交付，未确认的凭证下轮仍然可见")
    return ("本轮依次读到 8、9。只有 8 收到确认，下轮从头扫描得到 9、10。",)


def claim_scene(policy, case):
    if case == "checkpoint-claim-demo":
        return ("甲乙都扫到凭证 8。甲在第 10 秒领取，有效期 5 秒。乙在第 14 和 15 秒各尝试一次。",
                "哪次能接管？若第 14 秒已经收到交付确认，答案会怎样变化？")
    claim = policy.claim_pending_grant
    if claim is None:
        raise ValueError("需要 LAB-446")
    with grant_store() as (first, second):
        with first:
            first.execute("UPDATE bucket SET revision=8, payload='state-8'")
            first.execute("INSERT INTO grants VALUES (8, 'B')")
        grant = (8, "B")
        if case == "checkpoint-claim-flow":
            scan = policy.scan_pending_grants
            if scan is None:
                raise ValueError("需要 LAB-445")
            pages = [scan(db, 0, 8, 1) for db in (first, second)]
            if pages != [((grant,), None)] * 2:
                raise ValueError("两个投递者都应在领取前扫到凭证 8")
            grant = pages[1][0][0]
        for db, owner, now, expected in (
            (first, "甲", 10, (1, 15)), (second, "乙", 14, None),
            (second, "乙", 15, (2, 20)), (first, "甲", 20, None),
        ):
            with db:
                db.execute("BEGIN IMMEDIATE")
                if claim(db, grant, owner, now, 5) != expected or not db.in_transaction:
                    raise ValueError("请复核租约边界、交付确认和事务所有权")
            if now == 15:
                with second:
                    second.execute("INSERT INTO grant_acks VALUES (8, 'B')")
        if first.execute("SELECT * FROM grant_claims").fetchall() != [(8, "乙", 2, 20)]:
            raise ValueError("确认后应保留最后一次领取记录")
    return ("第 14 秒乙被拒绝，第 15 秒接管并确认。第 20 秒甲不能凭旧扫描结果再次领取。",)


def ack_scene(policy, case):
    if case == "checkpoint-ack-demo":
        return ("两个实例都叫 worker。第 15 秒新实例接管凭证 8，第 16 秒旧实例才发来确认。",
                "若新实例确认后丢失响应，第 21 秒再提交同一回执，还要检查租约是否过期吗？")
    ack = policy.acknowledge_grant
    if ack is None:
        raise ValueError("需要 LAB-447")
    flow = case == "checkpoint-ack-flow"
    claim, scan = policy.claim_pending_grant, policy.scan_pending_grants
    if flow and (claim is None or scan is None):
        raise ValueError("需要 LAB-445 和 LAB-446")
    grant = (8, "B")
    with grant_store() as (db, reader):
        with db:
            db.execute("UPDATE bucket SET revision=8, payload='state-8'")
            db.execute("INSERT INTO grants VALUES (8, 'B')")
            if flow:
                for now, generation in ((10, 1), (15, 2)):
                    if claim(db, grant, "worker", now, 5) != (generation, now + 5):
                        raise ValueError("同名接管也要递增代号")
            else:
                db.execute("INSERT INTO grant_claims VALUES (8, 'worker', 2, 20)")
        for generation, code, now, expected in ((1, "old", 16, "fenced"), (2, "new", 17, "accepted"),
                                                (2, "new", 21, "duplicate"), (1, "old", 22, "conflict")):
            with db:
                db.execute("BEGIN IMMEDIATE")
                if ack(db, grant, "worker", generation, code, now) != expected or not db.in_transaction:
                    raise ValueError("先区分历史确认和首次确认，再核对领取代号")
            pending = expected == "fenced"
            if flow and scan(reader, 0, 8, 1) != (((grant,) if pending else ()), None):
                raise ValueError("旧实例的迟到确认不能让凭证从扫描结果中消失")
            if reader.execute("SELECT * FROM grant_acks").fetchall() != ([] if pending else [grant]):
                raise ValueError("交付确认写入时机不正确")
            proofs = reader.execute("SELECT * FROM grant_proofs").fetchall()
            if proofs != ([] if pending else [(8, "worker", 2, "new")]):
                raise ValueError("确认来源必须与成功领取的代号和回执一致")
    return ("第 1 代迟到时凭证仍待投。第 2 代确认后，原样重试可核对，旧回执无法覆盖。",)


def audit_scene(policy, case):
    if case == "checkpoint-audit-demo":
        return ("版本 7 只剩领取记录，8 有确认却缺来源，9 尚待确认。若只查主凭证表，会漏掉谁？",
                "版本 9 收到正确确认后，又出现另一副本的确认。审计时应怎样报告？")
    audit = policy.audit_grant_evidence
    if audit is None:
        raise ValueError("需要 LAB-448")
    with grant_store() as (writer, reader):
        reader.execute("PRAGMA query_only=ON")
        with writer:
            writer.execute("UPDATE bucket SET revision=9, payload='state-9'")
            writer.executemany("INSERT INTO grants VALUES (?, ?)", ((8, "B"), (9, "A")))
            writer.execute("INSERT INTO grant_acks VALUES (8, 'B')")
            writer.executemany("INSERT INTO grant_claims VALUES (?, 'w', 1, 20)", ((7,), (9,)))
        history = ((7, "orphan"), (8, "legacy"))
        if audit(reader, 6, 9) != history + ((9, "pending"),):
            raise ValueError("检查只剩领取记录的版本和缺少来源的历史确认")
        with writer:
            writer.execute("BEGIN IMMEDIATE")
            if case == "checkpoint-audit-flow":
                ack = policy.acknowledge_grant
                if ack is None:
                    raise ValueError("需要 LAB-447")
                if ack(writer, (9, "A"), "w", 1, "r9", 15) != "accepted":
                    raise ValueError("版本 9 应由当前领取者确认")
            else:
                writer.execute("INSERT INTO grant_acks VALUES (9, 'A')")
                writer.execute("INSERT INTO grant_proofs VALUES (9, 'w', 1, 'r9')")
        if audit(reader, 6, 9) != history + ((9, "verified"),):
            raise ValueError("核对版本 9 的完整交付证据")
        with writer:
            writer.execute("INSERT INTO grant_acks VALUES (9, 'B')")
        if audit(reader, 6, 9) != history + ((9, "mismatch"),):
            raise ValueError("正确确认不能遮住额外的错配确认")
    return ("版本 7 缺主凭证，8 缺确认来源。版本 9 从 pending 变为 verified，出现错配后变为 mismatch。",)


@contextmanager
def grant_audit_store():
    with grant_store() as (writer, reader):
        mode = writer.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if mode != "wal":
            raise RuntimeError("审计演练需要 SQLite WAL 模式")
        reader.execute("PRAGMA query_only=ON")
        with writer:
            writer.execute("UPDATE bucket SET revision=9, payload='state-9'")
            writer.executemany("INSERT INTO grants VALUES (?, ?)", ((8, "B"), (9, "A")))
            writer.execute("INSERT INTO grant_claims VALUES (9, 'w', 1, 20)")
        yield writer, reader


def view_scene(policy, case):
    if case == "checkpoint-view-demo":
        return ("报告分两页读取凭证 8 和 9。第一页结束后，写者确认了 9，桶版本仍为 9。",
                "只固定版本上界能让两页来自同一时刻吗？下一轮应看到什么？")
    view = policy.grant_audit_view
    if view is None:
        raise ValueError("需要 LAB-449")
    audit = policy.audit_grant_evidence
    if case == "checkpoint-view-flow" and audit is None:
        raise ValueError("需要 LAB-448")
    with grant_audit_store() as (writer, reader):
        def page(after, ceiling):
            if case == "checkpoint-view-flow":
                return audit(reader, after, ceiling)
            # 固定样本仅有 8、9 两张凭证，确认与来源同时写入。
            row = reader.execute("SELECT count(*) FROM grant_acks WHERE revision=?", (ceiling,))
            return ((ceiling, "verified" if row.fetchone()[0] else "pending"),)

        with view(reader) as high:
            if high != 9 or page(0, 8) != ((8, "pending"),):
                raise ValueError("检查桶版本和第一页")
            with writer:
                writer.execute("INSERT INTO grant_acks VALUES (9, 'A')")
                writer.execute("INSERT INTO grant_proofs VALUES (9, 'w', 1, 'r9')")
            if page(8, high) != ((9, "pending"),):
                raise ValueError("第二页混入了快照建立后的确认")
        if reader.in_transaction:
            raise ValueError("本轮读事务未释放")
        with view(reader) as high:
            if high != 9 or page(8, high) != ((9, "verified"),):
                raise ValueError("下一轮应读到已提交的确认")
        if reader.in_transaction:
            raise ValueError("下一轮读事务未释放")
    return ("两轮上界都是 9。首轮第二页仍为 pending，下一轮才看到 verified。",)


def pressure_scene(policy, case):
    gate = policy.gate_audit_pressure
    if case == "checkpoint-pressure-band":
        if gate is None:
            raise ValueError("需要 LAB-450")
        paused = False
        trace = []
        for sample, expected in (
            ((0, 8, 7), ("admit", False, 1)),
            ((0, 9, 7), ("pause", True, 2)),
            ((0, -1, -1), ("defer", True, None)),
            ((0, 9, 8), ("pause", True, 1)),
            ((0, 9, 9), ("admit", False, 0)),
        ):
            result = gate(paused, sample, 0, 2)
            if result != expected:
                raise ValueError("检查两个阈值之间及缺测时是否保留暂停状态")
            action, paused, _ = result
            trace.append(f"采样 {sample}，动作 {action}")
        return tuple(trace)

    with grant_audit_store() as (writer, reader):
        def sample():
            return writer.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()

        def write_twice():
            samples = []
            for revision in (10, 11):
                with writer:
                    writer.execute("UPDATE bucket SET revision=?", (revision,))
                samples.append(sample())
            return samples

        if case == "checkpoint-pressure-demo":
            reader.execute("BEGIN")
            reader.execute("SELECT revision FROM bucket").fetchone()
            samples = write_twice()
            reader.rollback()
            return (f"持有快照时两次采样为 {samples[0]}、{samples[1]}，释放后为 {sample()}。",
                    "三列依次是忙标志、总帧数和已回写帧数。只看第一列会漏掉什么？")
        view = policy.grant_audit_view
        if view is None or gate is None:
            raise ValueError("需要 LAB-449 和 LAB-450")
        with view(reader) as ceiling:
            if ceiling != 9:
                raise ValueError("应在写入前固定版本 9 的快照")
            samples = write_twice()
        samples.append(sample())
        paused = False
        trace = []
        for row, expected in zip(samples, (("admit", False, 1), ("pause", True, 2), ("admit", False, 0))):
            decision = gate(paused, row, 0, 2)
            if decision != expected:
                raise ValueError(f"检查快照的持有时间和采样 {row} 对应的准入动作")
            action, paused, backlog = decision
            trace.append(f"未回写 {backlog} 帧，新审计动作 {action}")
        return tuple(trace)


def detach_scene(policy, case):
    if case == "checkpoint-detach-demo":
        return ("版本 8、9 的证据各占一行。报告生成前，版本 9 收到了确认。",
                "只缓存一行能否交付完整报告？缓存两行后，报告应引用哪个时刻的证据？")
    detach = policy.detach_audit_report
    if detach is None:
        raise ValueError("需要 LAB-451")
    flow = case == "checkpoint-detach-flow"
    view, audit = policy.grant_audit_view, policy.audit_grant_evidence
    if flow and (view is None or audit is None):
        raise ValueError("需要 LAB-448 和 LAB-449")
    rows = ((8, "pending"), (9, "pending"))
    with grant_audit_store() as (writer, reader):
        events = []

        @contextmanager
        def source():
            events.append("进入")
            if flow:
                with view(reader) as high:
                    pages = ((0, 8), (8, high))
                    yield high, (row for lo, hi in pages for row in audit(reader, lo, hi))
            else:
                yield 9, iter(rows)
            events.append("退出")

        def render(high, evidence):
            if events[-1] != "退出" or reader.in_transaction:
                raise ValueError("报告生成前必须释放读快照")
            events.append("生成")
            with writer:
                writer.execute("INSERT INTO grant_acks VALUES (9, 'A')")
                writer.execute("INSERT INTO grant_proofs VALUES (9, 'w', 1, 'r9')")
            if high != 9 or evidence != rows:
                raise ValueError("报告必须使用读取时的完整证据")
            return "快照中版本 8、9 均待确认"

        if detach(source(), 1, render) != ("overflow", None) or events != ["进入", "退出"]:
            raise ValueError("超限时应释放快照并放弃生成")
        events.clear()
        result = detach(source(), 2, render)
        if result != ("ready", "快照中版本 8、9 均待确认") or events != ["进入", "退出", "生成"]:
            raise ValueError("检查快照释放和报告生成顺序")
        if flow and audit(reader, 8, 9) != ((9, "verified"),):
            raise ValueError("新查询应看到生成期间写入的确认")
    return ("一行预算触发 overflow。两行预算下先释放快照，再生成报告。报告保留版本 9 当时的待确认状态。",)


def audit_line(row):
    return (json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def spool_scene(policy, case):
    rows = ((8, "pending"), (9, "pending"))
    first, second = map(audit_line, rows)
    memory, total = len(first), len(first + second)
    if case == "checkpoint-spool-demo":
        return (f"两行证据共 {total} 字节，内存阈值 {memory} 字节，允许转存本地临时文件。",
                f"若总上限分别是 {total - 1} 和 {total} 字节，哪次可以生成完整报告？")
    spool = policy.spool_audit_report
    if spool is None:
        raise ValueError("需要 LAB-452")
    flow = case == "checkpoint-spool-flow"
    view, audit = policy.grant_audit_view, policy.audit_grant_evidence
    if flow and (view is None or audit is None):
        raise ValueError("需要 LAB-448 和 LAB-449")
    with grant_audit_store() as (_, reader):
        @contextmanager
        def source():
            if flow:
                with view(reader) as high:
                    yield high, (row for lo, hi in ((0, 8), (8, high)) for row in audit(reader, lo, hi))
            else:
                yield 9, iter(rows)

        def factory(size):
            if size != memory:
                raise ValueError("请区分内存阈值和总上限")
            streams.append(SpooledTemporaryFile(max_size=size, mode="w+b"))
            return streams[-1]

        def render(high, stream):
            if reader.in_transaction or high != 9 or stream is not streams[-1]:
                raise ValueError("应在释放快照后借用同一条流")
            if tuple(stream) != (first, second):
                raise ValueError("请回到流开头并保留两行完整证据")
            rendered.append(high)
            return "两条待确认"

        for limit, expected in ((total - 1, ("overflow", None)), (total, ("ready", "两条待确认"))):
            streams, rendered = [], []
            outcome = spool(source(), memory, limit, factory, render)
            if outcome != expected or rendered != ([] if limit < total else [9]):
                raise ValueError("只有完整暂存的证据才能交付")
            if len(streams) != 1 or not streams[0].closed or reader.in_transaction:
                raise ValueError("检查临时流与快照的释放时机")
    return (f"上限 {total - 1} 字节时停止生成。上限 {total} 字节时转存并读回两行，临时流已关闭。",)


class IncompleteAudit(ValueError):
    """生成器提前返回，仍有未读证据。"""


def consume_scene(policy, case):
    if case == "checkpoint-consume-demo":
        return ("前两行凭证都已核实，第三行却有副本错配。生成器只读前两行就返回了报告。",
                "如果输入恰好只有两行，同样的读取动作还应被拒绝吗？")
    consume = policy.require_audit_consumption
    if consume is None:
        raise ValueError("需要 LAB-453")
    rows = ((7, "verified"), (8, "verified"), (9, "mismatch"))

    def generate(high, source):
        if high != 9 or (next(source), next(source)) != rows[:2]:
            raise ValueError("检查版本上界及逐行解码结果")
        return "前两条凭证已核实"

    def run(batch):
        @contextmanager
        def source():
            yield 9, iter(batch)

        def render(high, stream):
            return consume(high, stream, generate)

        if case == "checkpoint-consume-flow":
            spool = policy.spool_audit_report
            if spool is None:
                raise ValueError("需要 LAB-452")
            return spool(source(), 8, 256, SpooledTemporaryFile, render)
        with SpooledTemporaryFile(max_size=8, mode="w+b") as stream:
            stream.writelines(map(audit_line, batch))
            stream.seek(0)
            return "ready", render(9, stream)

    try:
        run(rows)
    except IncompleteAudit:
        pass
    else:
        raise ValueError("第三行尚未读取，必须拒绝交付")
    if run(rows[:2]) != ("ready", "前两条凭证已核实"):
        raise ValueError("恰好读完时应交付原文本")
    return ("三行输入时拦截漏读的错配记录。两行输入时生成器恰好读完，报告可交付。",)


def findings_scene(policy, case):
    if case == "checkpoint-findings-demo":
        return ("证据中 7 已核实，8 缺确认来源，9 副本错配。生成器读完三行，清单只列出 8 和 10。",
                "异常总数与清单长度相同。能否据此交付？")
    compare = policy.compare_audit_findings
    if compare is None:
        raise ValueError("需要 LAB-454")
    rows = ((7, "verified"), (8, "legacy"), (9, "mismatch"))
    draft = ((8, "legacy"), (10, "mismatch"))
    if case == "checkpoint-findings-flow":
        consume = policy.require_audit_consumption
        if consume is None:
            raise ValueError("需要 LAB-453")

        def generate(high, source):
            if high != 10 or tuple(source) != rows:
                raise ValueError("演练需要生成器读完三条原始证据")
            return json.dumps(draft)

        with SpooledTemporaryFile(max_size=8, mode="w+b") as stream:
            stream.writelines(map(audit_line, rows))
            stream.seek(0)
            text = consume(10, stream, generate)
        draft = tuple(map(tuple, json.loads(text)))
    if compare(iter(rows), iter(draft)) != ((9, "missing"), (10, "extra")):
        raise ValueError("数量相同仍须核对版本，分别报告漏报和误报")
    revised = ((8, "drift"), (9, "mismatch"), (9, "mismatch"))
    if compare(iter(rows), iter(revised)) != ((8, "changed"), (9, "duplicate")):
        raise ValueError("修订稿仍有状态错报与重复披露")
    if compare(iter(rows), iter(rows[1:])) != ():
        raise ValueError("已核实版本无需写进异常清单")
    return ("初稿漏报 9、误报 10。修订稿错报 8、重复列出 9。第三稿通过结构化清单核对。",)


def parse_scene(policy, case):
    if case == "checkpoint-parse-demo":
        return ('模型先给出 [[true,"legacy"]]，又给出 [[8,"legacy"],[8,"drift"]]。',
                "哪份清单无法进入对账？若把重复版本合并，会丢失什么信息？")
    parse = policy.parse_audit_findings
    if parse is None:
        raise ValueError("需要 LAB-455")
    for text, reason in (('[[8,"legacy"],[true,"drift"]]', "revision"),
                         ('[[8,"legacy"],[7,"pending"]]', "order"),
                         ('[[8,"legacy"],[9]]', "shape")):
        if parse(text, 9, 3) != (reason, 2, ()):
            raise ValueError("定位首个错误，拒绝整份清单且不泄漏前缀")
    evidence = ((8, "legacy"), (9, "drift"))
    draft = ((8, "legacy"), (8, "drift"), (9, "drift"))
    parsed = parse(json.dumps(draft), 9, 3)
    if parsed != ("ok", None, draft):
        raise ValueError("格式校验必须保留重复版本和原始顺序")
    if case == "checkpoint-parse-flow":
        compare = policy.compare_audit_findings
        if compare is None:
            raise ValueError("需要 LAB-454")
        if compare(iter(evidence), iter(parsed[2])) != ((8, "duplicate"),):
            raise ValueError("对账应识别第 8 版的重复披露")
        return ("三份格式错误的清单被拦截。第四份通过解析，对账发现版本 8 重复。",)
    return ("布尔版本、乱序和缺字段均定位到第 2 行。第四份清单保留三行供对账。",)


def repair_scene(policy, case):
    if case == "checkpoint-repair-demo":
        return ("首个错误依次为第 2 行版本错误、第 2 行状态错误、第 2 行版本错误。",
                "还剩两次修订机会。若只和上一轮比较，会漏掉什么？")
    repair = policy.repair_audit_findings
    if repair is None:
        raise ValueError("需要 LAB-456")
    bad = '[[8,"legacy"],[true,"drift"]]'
    other = '[[8,"legacy"],[9,"unknown"]]'
    changed = '[[8,"legacy"],[0,"drift"]]'
    errors = {bad: ("revision", 2, ()), other: ("status", 2, ()), changed: ("revision", 2, ())}
    if case == "checkpoint-repair-cycle":
        feedback = []
        drafts = iter((bad, other, changed))

        def alternate(hint):
            feedback.append(hint)
            return next(drafts)

        outcome = repair(alternate, errors.__getitem__, 4)
        if outcome != ("cycle", 3, ()) or feedback != [None, ("revision", 2), ("status", 2)]:
            raise ValueError("按错误码和位置识别循环，反馈中不要带原文")
        return ("第三轮原文发生变化，但第 2 行版本错误再次出现，停止修订。",)
    parse, compare = policy.parse_audit_findings, policy.compare_audit_findings
    if parse is None or compare is None:
        raise ValueError("需要 LAB-454 和 LAB-455")
    hints = []
    samples = iter(('[[false,"legacy"],[true,"drift"]]', bad, '[[8,"legacy"],[9,"pending"]]'))

    def generate(hint):
        hints.append(hint)
        return next(samples)

    outcome = repair(generate, lambda text: parse(text, 9, 2), 2)
    if hints != [None, ("revision", 1), ("revision", 2)]:
        raise ValueError("同一错误移到下一行时仍可修订")
    if outcome != ("parsed", 3, ((8, "legacy"), (9, "pending"))):
        raise ValueError("最后一次机会解析成功时应保留完整清单")
    evidence = ((8, "legacy"), (9, "drift"))
    if compare(iter(evidence), iter(outcome[2])) != ((9, "changed"),):
        raise ValueError("修订后仍要根据原始证据核对状态")
    return ("第三轮格式校验通过，对账发现版本 9 的状态被改写，暂缓交付。",)


def review_scene(policy, case):
    if case == "checkpoint-review-demo":
        return ("原稿正确披露版本 8，错报 9，漏报 10。修订稿修好了 9 和 10，却漏掉 8。",
                "错误数从两处降到一处。若拒绝修订稿，下一轮应反馈哪些版本？")
    review = policy.review_audit_revision
    if review is None:
        raise ValueError("需要 LAB-457")
    evidence = ((8, "legacy"), (9, "drift"), (10, "pending"))
    original = ((8, "legacy"), (9, "pending"))
    before = ((9, "changed"), (10, "missing"))
    if case == "checkpoint-review-flow":
        compare = policy.compare_audit_findings
        if compare is None:
            raise ValueError("需要 LAB-454")
        initial = compare(iter(evidence), iter(original))
        if initial != before:
            raise ValueError("原稿应有一处错报和一处漏报")
        before = initial
    rounds = (
        (evidence[1:], ((8, "missing"),), ("regressed", original, (9, 10))),
        (evidence[:2], ((10, "missing"),), ("partial", evidence[:2], (10,))),
        (evidence, (), ("ready", evidence, ())),
    )
    for candidate, after, expected in rounds:
        if case == "checkpoint-review-flow":
            actual = compare(iter(evidence), iter(candidate))
            if actual != after:
                raise ValueError("各稿都应对照同一份证据")
            after = actual
        result = review(original, candidate, before, after)
        if result != expected:
            raise ValueError("检查退步时保留的原稿与下一轮反馈版本")
        status, original, _ = result
        if status in ("partial", "ready"):
            before = after
    return ("首轮拒绝漏报 8 的修订稿。第二轮保留修好的 9，只反馈 10。第三轮清单通过核对。",)


def rebase_scene(policy, case):
    if case == "checkpoint-rebase-demo":
        return ("原稿漏报 8，版本 9 当时已核实。新证据显示 9 存在错配，修订稿只补了 8。",
                "若直接沿用原稿的旧差异，版本 9 的漏报会被归到谁头上？")
    rebase = policy.rebase_audit_diffs
    if rebase is None:
        raise ValueError("需要 LAB-458")
    old = ((7, "legacy"), (8, "pending"), (9, "verified"))
    new = (*old[:2], (9, "mismatch"))
    original, candidate = old[:1], old[:2]
    cached = ((8, "missing"),)
    delta = ((9, "missing"),)
    flow = case == "checkpoint-rebase-flow"
    compare, review = policy.compare_audit_findings, policy.review_audit_revision
    if flow and (compare is None or review is None):
        raise ValueError("需要 LAB-454 和 LAB-457")
    calls = []

    def refresh(evidence, findings):
        left, right = tuple(evidence), tuple(findings)
        calls.append((left, right))
        return compare(iter(left), iter(right)) if flow else delta

    before = rebase(old, new, original, cached, refresh)
    if calls != [(new[2:], ())] or before != cached + delta:
        raise ValueError("只重算版本 9，保留版本 8 的旧差异")
    if flow:
        after = compare(iter(new), iter(candidate))
        if after != delta or review(original, candidate, before, after) != ("partial", candidate, (9,)):
            raise ValueError("使用新快照上的两份差异审查修订稿")
        return ("原稿在新快照下漏报 8 和 9。修订稿补回 8，接受部分修复，下一轮只反馈 9。",)
    return ("仅重算版本 9。原稿在新证据下漏报 8 和 9。",)


def merge_scene(policy, case):
    if case == "checkpoint-merge-demo":
        return ("原稿列出 8 和 9。审阅者修改 8，模型删除 8 并补充 10。",
                "哪一处发生冲突？若模型保留原稿的 8，只补充 10，能否保留审阅者的修改？")
    merge = policy.merge_audit_drafts
    if merge is None:
        raise ValueError("需要 LAB-459")
    base = ((8, "legacy"), (9, "pending"))
    current = ((8, "drift"), (9, "pending"))
    added = ((10, "orphan"),)
    blocked = merge(base, current, base[1:] + added)
    if blocked != ("conflict", current, (8,)):
        raise ValueError("删除与修改冲突时应保留完整当前稿，不能提前追加 10")
    merged = merge(base, blocked[1], base + added)
    if merged != ("merged", current + added, ()):
        raise ValueError("独立修改应同时保留 8 的新状态和新增的 10")
    if case == "checkpoint-merge-flow":
        compare = policy.compare_audit_findings
        if compare is None:
            raise ValueError("需要 LAB-454")
        latest = ((8, "drift"), (9, "verified"), (10, "orphan"))
        if compare(iter(latest), iter(merged[1])) != ((9, "extra"),):
            raise ValueError("版本 9 已核实，应识别合并稿中的误报")
        return ("第二稿合并成功。最新证据显示版本 9 已核实，清单仍有误报，暂缓交付。",)
    return ("首稿在版本 8 冲突，保留当前稿。第二稿保留审阅者对 8 的修改并补充 10。",)


def choice_scene(policy, case):
    if case == "checkpoint-choice-demo":
        return ("版本 8 和 9 都有冲突，审阅者均选了模型稿。随后当前稿只改动了 9，模型稿未变。",
                "旧裁决还能沿用几项？若双方后来在 9 上达成一致，还应保留哪项裁决？")
    validate = policy.revalidate_audit_choices
    if validate is None:
        raise ValueError("需要 LAB-460")
    base = ((8, "legacy"), (9, "pending"))
    proposal = ((9, "drift"),)
    saved = {8: (("legacy",), ("drift",), (), "proposal"),
             9: (("pending",), ("legacy",), ("drift",), "proposal")}
    for status, conflicts, pending in (("orphan", (8, 9), (9,)), ("drift", (8,), ())):
        current = ((8, "drift"), (9, status))
        if case == "checkpoint-choice-flow":
            merge = policy.merge_audit_drafts
            if merge is None:
                raise ValueError("需要 LAB-459")
            result = merge(base, current, proposal)
            if result != ("conflict", current, conflicts):
                raise ValueError("请先核对本轮三方合并的冲突版本")
            conflicts = result[2]
        checked = validate(base, current, proposal, conflicts, saved.copy())
        if checked != ({8: saved[8]}, pending, (9,)):
            raise ValueError("区分需要重新审阅和冲突已消失的版本")
    return ("两种情形都可沿用 8 的裁决。9 的旧裁决均作废，只有仍冲突时才重新送审。",)


def history_scene(policy, case):
    if case == "checkpoint-history-demo":
        return ("凭证 8 和 9 的内容都与审阅时一致。8 曾被删除又恢复，9 的审阅时间早于日志保留边界。",
                "这两项裁决分别能从日志中确认什么？")
    trace = policy.trace_choice_history
    if trace is None:
        raise ValueError("需要 LAB-461")
    reviewed = {8: 12, 9: 7, 10: 10, 11: 14}
    candidates = (8, 9, 10)
    if case == "checkpoint-history-flow":
        validate = policy.revalidate_audit_choices
        if validate is None:
            raise ValueError("需要 LAB-460")
        base = tuple((v, "legacy") for v in reviewed)
        current = tuple((v, "drift" if v != 11 else "pending") for v in reviewed)
        saved = {v: (("legacy",), ("drift",), (), "current") for v in reviewed}
        checked = validate(base, current, (), tuple(reviewed), saved.copy())
        if checked != ({v: saved[v] for v in candidates}, (11,), (11,)):
            raise ValueError("凭证 11 的内容已变，应先排除旧裁决")
        candidates = tuple(checked[0])
    # 凭证 8 在修订 13 被删除，修订 15 恢复。凭证 10 在审阅时已看到修订 10。
    changes = ((15, 8), (10, 10), (13, 8), (16, 11), (17, 10))
    result = trace({v: reviewed[v] for v in candidates}, 10, 16, iter(changes))
    if result != ((8, "changed"), (9, "unknown"), (10, "keep")):
        raise ValueError("区分已知改动、缺失历史和可证实未变的版本")
    return ("凭证 8 曾删除再恢复，9 的历史不完整。只有凭证 10 可沿用旧裁决。",)


def suffix_scene(policy, case):
    if case == "checkpoint-suffix-demo":
        return ("已读完 (4, 8]。第二页返回时，修订 10 及以前的日志已清理，只能读到 (10, 13]。",
                "第三页清理到 13，读完 (13, 16]。在修订 9 和 10 做出的裁决，哪一项还可验证？")
    scan = policy.read_history_suffix
    if scan is None:
        raise ValueError("需要 LAB-462")
    pages = [(4, 4, 8, ((7, 8),)), (8, 10, 13, ((12, 9),)), (13, 13, 16, ())]

    def read(cursor, head):
        if not pages or (cursor, head) != (pages[0][0], 16):
            raise ValueError("按扫描进度翻页，固定本轮上界")
        return pages.pop(0)[1:]

    result = scan(4, 16, read)
    if pages or result != (10, ((12, 9),)):
        raise ValueError("检查缺口位置，末页为空也要核对覆盖范围")
    if case == "checkpoint-suffix-gap":
        return ("修订 9、10 缺失。末页清理到 13 时，(10, 13] 已经读完，仍可使用。",)
    trace = policy.trace_choice_history
    if trace is None:
        raise ValueError("需要 LAB-461")
    floor, rows = result
    decisions = trace({8: 9, 9: 10, 10: 10}, floor, 16, iter(rows))
    if decisions != ((8, "unknown"), (9, "changed"), (10, "keep")):
        raise ValueError("用连续区间复核裁决，注意审阅时刻等于下界的情况")
    return ("凭证 8 缺少历史，9 在修订 12 改过，只有 10 的裁决可沿用。",)


def revision_store(floor, rows):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE history_meta(floor INTEGER NOT NULL);
        CREATE TABLE history_changes(seq INTEGER PRIMARY KEY, revision INTEGER NOT NULL,
                                     version INTEGER NOT NULL);
        CREATE INDEX history_order ON history_changes(revision, seq);
    """)
    db.execute("INSERT INTO history_meta VALUES (?)", (floor,))
    db.executemany("INSERT INTO history_changes(revision, version) VALUES (?, ?)", rows)
    db.commit()
    return db


def revision_scene(policy, case):
    if case == "checkpoint-revision-demo":
        return ("修订 6 依次修改凭证 8、9、10。按两行截断后，下一页只查修订号大于 6 的记录。",
                "哪张凭证的旧裁决可能被误用？试把每页预算改成一个完整修订。")
    page = policy.read_revision_page
    if page is None:
        raise ValueError("需要 LAB-463")
    rows = ((6, 8), (6, 9), (6, 10), (11, 7))
    with closing(revision_store(3, ((3, 1), *rows, (15, 8)))) as db:
        expected = [(3, 6, rows[:3]), (6, 13, rows[3:])]

        def read(cursor, head):
            if not expected or (cursor, head) != (expected[0][0], 13):
                raise ValueError("请按完整修订推进游标")
            db.execute("BEGIN")
            with db:
                result = page(db, cursor, head, 1)
                if not db.in_transaction or result != expected.pop(0):
                    raise ValueError("保留调用方事务，按完整修订取页并检查尾页上界")
            if expected:
                with db:
                    db.execute("UPDATE history_meta SET floor = 6")
            return result

        if case == "checkpoint-revision-group":
            read(3, 13)
            return ("一个修订包含三行，凭证 10 的变更也在第一页。",)
        scan = policy.read_history_suffix
        if scan is None:
            raise ValueError("需要 LAB-462")
        if scan(3, 13, read) != (3, rows) or expected:
            raise ValueError("检查页间清理到游标时已读记录是否仍保留")
    return ("两页共四行。清理到修订 6 时第一页已读完，第二页覆盖到修订 13。",)


def chunk_scene(policy, case):
    if case == "checkpoint-chunk-demo":
        return ("修订 6 修改了凭证 8、9、10，修订 11 修改了凭证 7。每块最多两行。",
                "第一块刚装满时消费者暂停。此刻若把进度记到修订 6，重启会跳过谁？")
    chunk = policy.chunk_revisions
    if chunk is None:
        raise ValueError("需要 LAB-464")
    rows = ((6, 8), (6, 9), (6, 10), (11, 7))
    with closing(revision_store(3, rows)) as db:
        query = "SELECT revision, version FROM history_changes ORDER BY revision, seq"
        with closing(db.execute(query)) as cursor:
            chunks = chunk(cursor, 2)
            first = next(chunks, None)
            if first != (6, (8, 9), False):
                raise ValueError("第一块尚未覆盖修订 6")
            if case == "checkpoint-chunk-stop":
                if cursor.fetchone() != (11, 7):
                    raise ValueError("确认块边界只需预读一行")
                return ("消费者暂停，修订 6 尚未完成，恢复进度仍为 3。",)
            trace = policy.trace_choice_history
            if trace is None:
                raise ValueError("需要 LAB-461")

            def changes():
                for version in first[1]:
                    yield first[0], version
                for expected in ((6, (10,), True), (11, (7,), True)):
                    block = next(chunks, None)
                    if block != expected:
                        raise ValueError("检查跨块凭证与末块标记")
                    for version in block[1]:
                        yield block[0], version
                if next(chunks, None) is not None:
                    raise ValueError("日志结束后不应产生多余块")

            stream = changes()
            result = trace({10: 3, 7: 11}, 3, 11, stream)
            if next(stream, None) is not None or result != ((7, "keep"), (10, "changed")):
                raise ValueError("复核时不能遗漏第二块的变更")
    return ("第二块补齐修订 6，凭证 10 需要重审。凭证 7 已在修订 11 审阅。",)


def rechunk_scene(policy, case):
    if case == "checkpoint-rechunk-demo":
        return ("修订 6 的四行依次是 8、9、9、10。旧块大小为 2，第一块已生效。",
                "重启后每块读 3 行。跳过一个新块会遗漏哪一行？")
    resume = policy.resume_revision
    if resume is None:
        raise ValueError("需要 LAB-465")
    versions = (8, 9, 9, 10)
    if case == "checkpoint-rechunk-seal":
        chunks = iter(((6, (8, 9, 9), False), (6, (10,), True)))
        if tuple(resume(6, versions, chunks)) != ((4, (), True),):
            raise ValueError("四行都已生效，只需补完成标记")
        return ("偏移 4 处补记修订完成，不重复执行任何一行。",)
    chunk = policy.chunk_revisions
    if chunk is None:
        raise ValueError("需要 LAB-464")
    rows = tuple((6, v) for v in versions) + ((11, 7),)
    chunks = chunk(iter(rows), 3)
    pending = tuple(resume(6, versions[:2], chunks))
    if pending != ((2, (9,), False), (3, (10,), True)):
        raise ValueError("第二次出现的凭证 9 仍需处理，检查偏移和末块标记")
    if next(chunks, None) != (11, (7,), True):
        raise ValueError("恢复修订 6 时不能消费下一修订的块")
    return ("从偏移 2 继续处理凭证 9 和 10，修订 11 留给下一轮。",)


def revision_sink():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE revision_progress(revision INTEGER PRIMARY KEY, next_pos INTEGER NOT NULL,
                                       sealed INTEGER NOT NULL);
        CREATE TABLE applied_rows(revision INTEGER NOT NULL, pos INTEGER NOT NULL,
                                  version INTEGER NOT NULL, PRIMARY KEY(revision, pos));
        CREATE TABLE review_counts(version INTEGER PRIMARY KEY, hits INTEGER NOT NULL);
    """)
    return db


def trigger_scene(policy, case):
    if case == "checkpoint-trigger-demo":
        return ("修订 6 已处理第 0 行。下一条 INSERT 同时写第 1、3 行，中间缺了第 2 行。",
                "如果第 1 行已经增加了复核次数，拒绝第 3 行时应撤销哪些写入？")
    install = policy.install_revision_trigger
    if install is None:
        raise ValueError("需要 LAB-466")
    with closing(revision_sink()) as db:
        db.execute("BEGIN")
        db.execute("INSERT INTO revision_progress VALUES (6,0,0)")
        install(db)
        if not db.in_transaction:
            raise ValueError("安装触发器不能提交调用方事务")
        db.execute("INSERT INTO applied_rows VALUES (6,0,9)")
        if case == "checkpoint-trigger-abort":
            try:
                db.execute("INSERT INTO applied_rows VALUES (6,1,9),(6,3,8)")
            except sqlite3.IntegrityError:
                pass
            else:
                raise ValueError("必须拒绝跳号")
            expected = ((1,), [(9, 1)], [(0, 9)])
            message = "整条插入语句已撤销，先前第 0 行和一次复核仍在。"
        else:
            resume = policy.resume_revision
            if resume is None:
                raise ValueError("需要 LAB-465")
            saved = tuple(v for v, in db.execute("SELECT version FROM applied_rows ORDER BY pos"))
            pending = tuple(resume(6, saved, iter(((6, (9, 9, 8), True),))))
            if pending != ((1, (9, 8), True),):
                raise ValueError("核对已处理行后再追加剩余两行")
            start, versions, _ = pending[0]
            db.executemany("INSERT INTO applied_rows VALUES (6,?,?)", enumerate(versions, start))
            expected = ((3,), [(8, 1), (9, 2)], [(0, 9), (1, 9), (2, 8)])
            message = "共处理三行，凭证 9 复核两次，凭证 8 复核一次。"
        state = (db.execute("SELECT next_pos FROM revision_progress WHERE revision=6").fetchone(),
                 db.execute("SELECT * FROM review_counts ORDER BY version").fetchall(),
                 db.execute("SELECT pos, version FROM applied_rows ORDER BY pos").fetchall())
        if not db.in_transaction or state != expected:
            raise ValueError("核对外层事务、行记录、进度和复核次数")
        return (message,)


def probe_scene(policy, case):
    if case == "checkpoint-probe-demo":
        return ("已有位置 0，批次依次追加位置 1、2、3、2、4。第 4 次写入遇到重复键。",
                "如果直接重试前两行，第一次试写留下的记录会怎样影响定位？")
    probe = policy.probe_revision_batch
    if probe is None:
        raise ValueError("需要 LAB-467")
    with closing(revision_sink()) as db:
        db.execute("BEGIN")
        db.execute("INSERT INTO revision_progress VALUES (6,0,0)")
        positions = (1, 2, 3, 2, 4)
        expected = 3
        if case == "checkpoint-probe-flow":
            if policy.install_revision_trigger is None:
                raise ValueError("需要 LAB-466")
            policy.install_revision_trigger(db)
            positions = (1, 2, 4, 5, 6)
            expected = 2
        db.execute("INSERT INTO applied_rows VALUES (6,0,9)")

        def snapshot():
            return tuple(tuple(db.execute(sql)) for sql in (
                "SELECT * FROM applied_rows", "SELECT * FROM revision_progress",
                "SELECT * FROM review_counts"))

        original = snapshot()
        attempts = []

        def write(k):
            if not db.in_transaction or snapshot() != original:
                raise ValueError("下一次试写前必须撤销上次的行与计数")
            attempts.append(k)
            if not 1 <= k <= 5 or len(attempts) > 3:
                raise ValueError("五行批次最多试写三个非空前缀")
            db.executemany("INSERT INTO applied_rows VALUES (6,?,9)", ((p,) for p in positions[:k]))

        index = probe(db, len(positions), write)
        if index != expected or not attempts or not db.in_transaction or snapshot() != original:
            raise ValueError("核对首错下标与试写前的事务状态")
        return (f"试写前缀长度为 {attempts}。首错下标 {index}，对应位置 {positions[index]}，原记录未变。",)


def minimax_scene(policy, case):
    if case == "checkpoint-minimax-demo":
        return ("七行批次按试写前缀长度收费。某条路径依次试写 4、6、7 行，共花 17。",
                "若预算只有 15，允许第四次试写能否保证定位首错或确认全部成功？")
    plan = policy.plan_revision_probes
    if plan is None:
        raise ValueError("需要 LAB-468")
    costs = tuple(range(1, 8))
    strict, relaxed = plan(costs, 3), plan(costs, 4)
    if strict != (17, 4) or relaxed != (15, 6):
        raise ValueError("比较每个首轮选择后两种结果的最坏累计费用")
    if case == "checkpoint-minimax-plan":
        return (f"预算 15 无法覆盖三次上限下的最坏费用 {strict[0]}。"
                f"放宽至四次后，首轮试写 {relaxed[1]} 行，最坏费用 {relaxed[0]}。",)
    probe = policy.probe_revision_batch
    if probe is None:
        raise ValueError("需要 LAB-467")
    attempts = []
    with closing(revision_sink()) as db:
        db.execute("BEGIN")

        def write(k):
            if not 1 <= k <= 7 or len(attempts) >= 3:
                raise ValueError("原策略最多试写三次")
            attempts.append(k)
            db.executemany("INSERT INTO applied_rows VALUES (6,?,9)", ((i,) for i in range(k)))

        result = probe(db, 7, write)
        if result is not None or not db.in_transaction or db.execute("SELECT * FROM applied_rows").fetchone():
            raise ValueError("合法批次试写后应保留原事务且没有残留行")
    spent = sum(costs[k - 1] for k in attempts)
    if spent != strict[0]:
        raise ValueError("核对七行全部成功时三次试写的路径")
    return (f"原策略实际试写 {attempts}，花费 {spent}。四次方案的最坏费用为 {relaxed[0]}。",)


def replan_scene(policy, case):
    if case == "checkpoint-replan-demo":
        return ("七行批次的前六行试写成功。第七行所在的整批试写超时，费用已扣。",
                "预算 15 已花 13。此刻能否断言第七行有错？还能再花 7 重试吗？")
    run = policy.run_revision_probes
    if run is None:
        raise ValueError("需要 LAB-469")
    prices = tuple(range(1, 8))
    retry = case == "checkpoint-replan-flow"
    if retry and policy.plan_revision_probes is None:
        raise ValueError("需要 LAB-468")
    events = [(prices, 4, (15, 6)), (6, True), ((7,), 3, (7, 1)),
              (7, None), ((7,), 2, (7, 1))]
    if retry:
        events.append((7, False))

    def step(*args):
        if not events or events[0][:-1] != args:
            raise ValueError("核对局部费用、剩余次数和实际试写长度")
        expected = events.pop(0)[-1]
        return expected

    def plan(local, left):
        expected = step(local, left)
        actual = policy.plan_revision_probes(local, left) if retry else expected
        if actual != expected:
            raise ValueError("检查剩余候选的最坏费用与局部长度")
        return actual

    result = run(prices, 4, 20 if retry else 15, plan, lambda k: step(k))
    if events or result != ((6, 6, 20) if retry else (6, 7, 13)):
        raise ValueError("超时应计费，只有确定结果才能缩小候选范围")
    if retry:
        return ("预算 20 足够重试，确认首错下标为 6，费用共 20。",)
    return ("已花 13，余下 2 不够重试。第七行出错与全部成功仍有可能。",)


def transfer_scene(policy, case):
    if case == "checkpoint-transfer-demo":
        return ("前三行试写成功，整批四行试写超时。用户只替换第二行，第三、四行内容未变。",
                "旧结论能覆盖新批次的前三行吗？如果数据库快照也已变化呢？")
    transfer = policy.transfer_probe_evidence
    if transfer is None:
        raise ValueError("需要 LAB-470")
    rows = tuple((6, i, v) for i, v in enumerate((8, 9, 9, 7)))
    edited = (rows[0], (6, 1, 11), *rows[2:])
    state = (3, 4, 7)
    if case == "checkpoint-transfer-flow":
        run = policy.run_revision_probes
        if run is None:
            raise ValueError("需要 LAB-469")
        events = [((1, 2, 3, 4), 3, (7, 3)), (3, True), ((4,), 2, (4, 1)), (4, None),
                  ((4,), 1, (4, 1))]

        def step(*args):
            if not events or events[0][:-1] != args:
                raise ValueError("核对试写长度与超时后的剩余次数")
            return events.pop(0)[-1]

        state = run((1, 2, 3, 4), 3, 7, lambda costs, left: step(costs, left), lambda k: step(k))
        if events or state != (3, 4, 7):
            raise ValueError("整批超时后应保留两种可能并计费")
    if transfer(rows, edited, 12, 12, state) != (1, 4, 7):
        raise ValueError("替换第二行后不能跳过该行继续复用")
    if transfer(rows, edited, 12, 13, state) != (0, 4, 7):
        raise ValueError("新快照要重验，旧费用仍计入账单")
    return ("同一快照下只确认首行成功。换快照后全部重验，两种情况都已花费 7。",)


def reconcile_scene(policy, case):
    if case == "checkpoint-reconcile-demo":
        return ("甲乙都继承了编号 10 的试写，费用为 3。随后各自试写一次，各花 4，编号分别为 11、12。",
                "若只保留两张总额为 7 的账单，怎样判断哪些费用重复？")
    reconcile = policy.reconcile_probe_reports
    if reconcile is None:
        raise ValueError("需要 LAB-471")
    left = (3, 4)
    if case == "checkpoint-reconcile-flow":
        transfer = policy.transfer_probe_evidence
        if transfer is None:
            raise ValueError("需要 LAB-470")
        old = ((6, 0, 8), (6, 1, 9), (6, 2, 9), (6, 3, 7))
        new = (old[0], (6, 1, 11), *old[2:])
        state = transfer(old, new, 12, 12, (3, 4, 7))
        if state != (1, 4, 7):
            raise ValueError("先把旧分支证据转换到新批次")
        left = state[:2]
    reports = (("left", *left, ((10, 3), (11, 4))), ("right", 0, 2, ((10, 3), (12, 4))))
    result = reconcile(4, iter(reports))
    if case == "checkpoint-reconcile-conflict":
        if result != (None, 11, ("left", "right")):
            raise ValueError("保留冲突边界的出处，并核对共享费用")
        return ("左分支要求首错至少为 3，右分支要求至多为 2。暂停定位，总费用 11。",)
    if result != ((1, 2), 11, None):
        raise ValueError("核对转换后的共同区间和试写编号")
    return ("转换后首错候选为 1 到 2，编号 10 只计一次，总费用 11。",)


def ground_scene(policy, case):
    if case == "checkpoint-ground-demo":
        return ("甲依赖乙，乙依赖甲或原始报告。原始报告刚被撤销，另有丙持有独立证据。",
                "甲乙还能限制首错范围吗？撤销报告会退还它产生的试写费用吗？")
    ground = policy.ground_probe_reports
    if ground is None:
        raise ValueError("需要 LAB-472")
    rows = (("a", 3, 4, ((1, 3),)), ("b", 3, 4, ((1, 3), (2, 4))),
            ("source", 3, 4, ((1, 3),)), ("c", 0, 2, ((3, 5),)))
    proofs = {"a": (("b",),), "b": (("a",), ("source",))}
    checked = ground(4, rows, {"source", "c"}, {"source"}, proofs)
    expected = (("a", 0, 4, ((1, 3),)), ("b", 0, 4, ((1, 3), (2, 4))),
                ("source", 0, 4, ((1, 3),)), rows[3])
    if checked != expected:
        raise ValueError("循环缺少独立依据，放宽区间时仍要保留每份账单")
    if case == "checkpoint-ground-cycle":
        return ("甲乙失去依据，只有丙仍能限制首错范围。四份账单均保留。",)
    reconcile = policy.reconcile_probe_reports
    if reconcile is None:
        raise ValueError("需要 LAB-471")
    if reconcile(4, iter(checked)) != ((0, 2), 12, None):
        raise ValueError("复核后再合并，检查原始报告和派生报告共享的试写编号")
    return ("首错候选为 0 到 2，三次试写合计 12。",)


def review_sources_scene(policy, case):
    if case == "checkpoint-sources-demo":
        return ("甲乙各有一份费用为 3 的独立依据，也能共用费用为 5 的快照。",
                "若目标是同时复核甲乙，逐份选最便宜的依据会多花多少？")
    select = policy.select_review_sources
    if select is None:
        raise ValueError("需要 LAB-473")
    costs = {"shared": 5, "a": 3, "b": 3}
    targets = {"left", "right"}
    rows = tuple((name, 1, 1, ()) for name in (*costs, "left", "right"))
    proofs = {"left": (("a",), ("shared",)), "right": (("b",), ("shared",))}
    attempts = []

    def supported(chosen):
        if not isinstance(chosen, frozenset) or not chosen <= costs.keys():
            raise ValueError("只能选择已列出的独立来源")
        attempts.append(chosen)
        if case == "checkpoint-sources-flow":
            ground = policy.ground_probe_reports
            if ground is None:
                raise ValueError("需要 LAB-472")
            checked = ground(2, rows, set(chosen), set(), proofs)
            return {name for name, lo, hi, _ in checked if (lo, hi) == (1, 1)}
        return {name for name, source in (("left", "a"), ("right", "b"))
                if source in chosen or "shared" in chosen}

    result = select(costs, targets, supported)
    if result != (5, ("shared",)) or attempts != [set(), {"a"}, {"b"}, {"shared"}]:
        raise ValueError("核对共享来源的费用，找到最优方案后立即停止")
    return ("两份报告共用一份快照，复核费用为 5，比各自复核节省 1。",)


def rank_sources_scene(policy, case):
    if case == "checkpoint-rank-demo":
        return ("两个独立来源 a、b 各花 3，共享快照花 5。空集也占一次检查。",
                "只能检查三个组合时，能否证明没有同时支持甲乙的组合？")
    rank = policy.rank_review_sources
    if rank is None:
        raise ValueError("需要 LAB-474")
    costs = {"shared": 5, "a": 3, "b": 3}
    if case == "checkpoint-rank-limit":
        if tuple(rank(costs, 3)) != ((0, ()), (3, ("a",)), (3, ("b",))):
            raise ValueError("空集也占名额，同价来源按名称排序")
        return ("前三项都不满足目标。搜索达到上限，仍有组合尚未检查。",)
    select = policy.select_review_sources
    if select is None:
        raise ValueError("需要 LAB-473")
    stream = rank(costs, 8)
    checked = []

    def supported(chosen):
        item = next(stream, None)
        if item != (sum(costs[name] for name in chosen), tuple(sorted(chosen))):
            raise ValueError("生成顺序与实际复核顺序不一致")
        checked.append(item)
        return {name for name, source in (("left", "a"), ("right", "b"))
                if source in chosen or "shared" in chosen}

    result = select(costs, {"left", "right"}, supported)
    if result != (5, ("shared",)) or checked != [(0, ()), (3, ("a",)), (3, ("b",)), result]:
        raise ValueError("应在首次覆盖两个目标时停止")
    return ("第 4 项共享快照支持两个目标，停止读取其余 4 项。",)


def review_race_scene(policy, case):
    if case == "checkpoint-race-demo":
        return ("空集、a、b、共享快照依次派发，费用为 0、3、3、5。共享快照先通过，随后 a 也通过。",
                "此时谁还能改变答案？哪项任务可以立即撤销？")
    race = policy.race_review_sources
    if race is None:
        raise ValueError("需要 LAB-475")
    rows = ((0, ()), (3, ("a",)), (3, ("b",)), (5, ("shared",)))
    items = iter((*rows, (6, ("a", "b"))))
    if case == "checkpoint-race-flow":
        if policy.rank_review_sources is None:
            raise ValueError("需要 LAB-474")
        items = policy.rank_review_sources({"shared": 5, "a": 3, "b": 3}, 8)
    events = [("start", i, row) for i, row in enumerate(rows)]
    events.extend([("wait", (0, 1, 2, 3)), ("wait", (0, 1, 2)), ("cancel", 2), ("wait", (0,))])
    replies = iter(((3, True), (1, True), (0, False)))

    def record(*event):
        if not events or events.pop(0) != event:
            raise ValueError("检查派发顺序、仍在运行的任务和撤销时机")

    def receive(active):
        record("wait", active)
        return next(replies)

    result = race(items, 4, lambda i, item: record("start", i, item),
                  receive, lambda i: record("cancel", i))
    if events or result != rows[1]:
        raise ValueError("首个通过的快照仍可能被更早的候选替代")
    return ("撤销 b，等空集失败后选择 a。所选方案报价为 3，先通过的共享快照报价为 5。",)


def drain_review_scene(policy, case):
    if case == "checkpoint-drain-demo":
        return ("已向任务 2、3 发出撤销请求，分别预留 5、7。任务 2 确认取消并收费 2，任务 3 已消耗 3。",
                "任务 3 尚未退出，现在可以释放多少额度？")
    drain = policy.drain_review_cancellations
    if drain is None:
        raise ValueError("需要 LAB-476")
    caps = {2: 5, 3: 7}
    receipts = iter(((3, "running", 3), (2, "cancelled", 2), (3, "running", 1),
                     (3, "done", 6), (8, "done", 1)))
    if case == "checkpoint-drain-pending":
        if drain(caps, receipts, 3) != (5, 4, (3,)) or next(receipts, None) != (3, "done", 6):
            raise ValueError("核对读取上限、乱序进度与尚未结算的额度")
        return ("已知至少花费 5，任务 3 还要预留 4，本轮可释放 3。",)
    race = policy.race_review_sources
    if race is None:
        raise ValueError("需要 LAB-475")
    rows = ((0, ()), (3, ("a",)), (3, ("b",)), (5, ("shared",)))
    started, cancelled = [], []
    replies = iter(((1, True), (0, False)))
    chosen = race(iter(rows), 4, lambda i, row: started.append((i, row)),
                  lambda active: next(replies), cancelled.append)
    if started != list(enumerate(rows)) or cancelled != [2, 3] or chosen != rows[1]:
        raise ValueError("先确认胜出方案和实际撤销的任务")
    result = drain({i: caps[i] for i in cancelled}, receipts, 8)
    if result != (8, 0, ()) or next(receipts, None) != (8, "done", 1):
        raise ValueError("迟到完成仍要计费，全部结算后停止读取")
    return ("仍选 a。撤销任务中一项取消、一项完成，共收费 8，额外预留归零。",)


def route_review_scene(policy, case):
    if case == "checkpoint-route-demo":
        return ("第 8、9 轮都用了任务 2。队首依次是第 8 轮进度、第 8 轮终态、第 9 轮终态。",
                "暂存区只有一个位置。第 9 轮先来取消息时，哪条回执必须留在队首？")
    route = policy.route_review_receipts
    if route is None:
        raise ValueError("需要 LAB-477")
    messages = ((8, 2, "running", 3), (8, 2, "done", 6), (9, 2, "cancelled", 1))
    inbox = deque(messages)
    pull = route(inbox, 1)
    if pull(9) != ("blocked", 8) or tuple(inbox) != messages[1:]:
        raise ValueError("暂存已满时必须保留其他轮次的队首")
    if case == "checkpoint-route-full":
        if pull(8) != ("ready", messages[0][1:]) or tuple(inbox) != messages[1:]:
            raise ValueError("优先取回本轮最早的暂存消息")
        return ("第 8 轮先取回进度，腾出一个位置。两条终态仍在共享队列。",)
    drain = policy.drain_review_cancellations
    if drain is None:
        raise ValueError("需要 LAB-476")

    def receipts(epoch):
        while True:
            status, payload = pull(epoch)
            if status != "ready":
                return
            yield payload

    for epoch, cap, spent in ((8, 7, 6), (9, 2, 1)):
        if drain({2: cap}, receipts(epoch), 3) != (spent, 0, ()):
            raise ValueError("同编号的任务必须按轮次分别结算")
    if inbox:
        raise ValueError("仍有未交付的终态回执")
    return ("第 8 轮任务 2 收费 6，第 9 轮任务 2 收费 1。",)


def receipt_waiters_scene(policy, case):
    if case == "checkpoint-waiters-demo":
        return ("第 9、8 轮依次等待，暂存容量为 1。队列依次有第 8、6、9 轮的回执。",
                "第 9 轮被未登记的第 6 轮挡住。谁能腾出空间？")
    schedule = policy.schedule_receipt_waiters
    if schedule is None:
        raise ValueError("需要 LAB-478")
    a, b = (2, "running", 3), (2, "done", 4)
    if case == "checkpoint-waiters-yield":
        calls = []
        result = schedule((9, 7, 8), 1, lambda epoch: calls.append(epoch) or ("blocked", 8))
        if calls != [9] or result != ((), (8, 9, 7)):
            raise ValueError("预算用完时也要保存下一次的唤醒顺序")
        return ("本次没有交付。下次先唤醒第 8 轮，再重试第 9 轮。",)
    route = policy.route_review_receipts
    if route is None:
        raise ValueError("需要 LAB-477")
    inbox = deque(((8, *a), (6, 2, "cancelled", 1), (9, *b)))
    pull = route(inbox, 1)
    calls = []

    def request(epoch):
        calls.append(epoch)
        if len(calls) > 3 or epoch not in (8, 9):
            raise ValueError("只调度已登记的轮次，遵守读取预算")
        return pull(epoch)

    result = schedule((9, 8), 3, request)
    if calls != [9, 8, 9] or result != (((8, a), (9, b)), ()):
        raise ValueError("第 8 轮取走暂存回执后应重试第 9 轮")
    if pull(6) != ("ready", (2, "cancelled", 1)):
        raise ValueError("未登记轮次的回执不能丢失")
    return ("第 8 轮腾出空间，第 9 轮重试成功。第 6 轮随后登记，仍能取回自己的回执。",)


def receipt_park_scene(policy, case):
    if case == "checkpoint-park-demo":
        return ("第 9、8 轮各用一个时间片读到空队列。第三个时间片没有新消息，第四个时间片有新消息。",
                "哪些时间片应该调用调度器？等待顺序是否需要重置？")
    resume = policy.resume_receipt_poll
    if resume is None:
        raise ValueError("需要 LAB-479")
    calls = []
    receipt = (2, "done", 4)
    orders = [(9, 8), (8, 9), (9, 8)]

    def step(order):
        if len(calls) >= len(orders) or order != orders[len(calls)]:
            raise ValueError("检查跨时间片的等待顺序和休眠状态")
        calls.append(order)
        if case == "checkpoint-park-flow":
            schedule = policy.schedule_receipt_waiters
            if schedule is None:
                raise ValueError("需要 LAB-478")
            return schedule(order, 1, lambda epoch: ("ready", receipt)
                            if len(calls) == 3 and epoch == 9 else ("empty", None))
        return ((), order[::-1]) if len(calls) < 3 else (((9, receipt),), (8,))

    tick = resume((9, 8), step)
    for version, status, delivered, waiting, attempts in (
        (4, "runnable", (), (8, 9), 1), (4, "parked", (), (9, 8), 2),
        (4, "parked", (), (9, 8), 2), (5, "runnable", ((9, receipt),), (8,), 3),
    ):
        if tick(version) != (status, delivered, waiting) or len(calls) != attempts:
            raise ValueError("两轮都读空后暂停，外部版本变化才恢复")
    return ("四个时间片只读取三次。第 9 轮收到新回执，第 8 轮继续等待。",)


class ReceiptSignal:
    """回执生产者的变更通知，关闭后版本不再推进。"""

    def __init__(self):
        self.changed = Condition()
        self.version = 0
        self.closed = False

    def publish(self):
        with self.changed:
            if self.closed:
                raise RuntimeError("通知已关闭")
            self.version += 1
            self.changed.notify_all()

    def close(self):
        with self.changed:
            self.closed = True
            self.changed.notify_all()


def receipt_signal_scene(policy, case):
    if case == "checkpoint-signal-demo":
        return ("第 9 轮在版本 0 读空。进入等待前，生产者发出最后一次通知并关闭。",
                "广播已结束，截止时间也到了。怎样保证最后一条回执仍有机会交付？")
    wait = policy.await_receipt_signal
    if wait is None:
        raise ValueError("需要 LAB-480")
    signal = ReceiptSignal()
    inbox = deque()
    if case == "checkpoint-signal-flow":
        resume = policy.resume_receipt_poll
        if resume is None:
            raise ValueError("需要 LAB-479")

        def step(order):
            if not inbox:
                return (), order
            return ((order[0], inbox.popleft()),), ()

        tick = resume((9,), step)
        if tick(0) != ("parked", (), (9,)):
            raise ValueError("首次读空应暂停轮询")
    inbox.append((2, "done", 4))
    signal.publish()
    signal.close()
    status, version = wait(signal, 0, 10, lambda: 10)
    if (status, version) != ("changed", 1):
        raise ValueError("关闭时仍有未读版本，先处理最后一次通知")
    if case == "checkpoint-signal-flow":
        if tick(version) != ("done", ((9, (2, "done", 4)),), ()) or inbox:
            raise ValueError("唤醒后应重新读取队列并交付回执")
    if wait(signal, version, 10, lambda: 10) != ("closed", 1):
        raise ValueError("已追上最终版本，应结束等待")
    return ("先观察到版本 1 的变化，再确认生产者已关闭。",)


class ReceiptRing:
    """每次追加一条不可变回执，在同一把锁内更新版本并广播。"""

    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("容量必须为正")
        self.signal = ReceiptSignal()
        self.slots = [None] * capacity

    def append(self, receipt):
        with self.signal.changed:
            if self.signal.closed:
                raise RuntimeError("通知已关闭")
            version = self.signal.version
            self.slots[version % len(self.slots)] = (version + 1, receipt)
            self.signal.publish()

    def close(self):
        self.signal.close()


def receipt_ring_scene(policy, case):
    if case == "checkpoint-ring-demo":
        return ("缓冲区只能保存三条回执。甲已读版本 1，乙已读版本 2。两人收到版本 4 的通知。",
                "读取前又写入版本 5。谁还能连续读下去？")
    read = policy.read_receipt_ring
    if read is None:
        raise ValueError("需要 LAB-481")
    ring = ReceiptRing(3)
    for i in range(1, 5):
        ring.append((2, "running", i))
    if case == "checkpoint-ring-flow":
        wait = policy.await_receipt_signal
        if wait is None:
            raise ValueError("需要 LAB-480")
        for seen in (1, 2):
            if wait(ring.signal, seen, 0, lambda: 0) != ("changed", 4):
                raise ValueError("两位消费者都应观察到版本变化")
    ring.append((2, "done", 5))
    ring.close()
    if read(ring, 1, 2) != ("gap", 5, ()):
        raise ValueError("甲需要的版本 2 已被覆盖，不能跳过缺口")
    if read(ring, 2, 2) != ("data", 5, ((3, (2, "running", 3)), (4, (2, "running", 4)))):
        raise ValueError("乙应跨槽位按版本读到 3 和 4")
    if read(ring, 4, 2) != ("data", 5, ((5, (2, "done", 5)),)):
        raise ValueError("关闭后仍需交付剩余终态")
    return ("甲需补回版本 2。乙分两次读到版本 3、4、5，终态没有遗漏。",)


def receipt_bridge_scene(policy, case):
    if case == "checkpoint-bridge-demo":
        return ("已处理版本 1，内存只剩版本 3 到 5。读取归档期间版本 6 到达，覆盖版本 3。",
                "先读哪一段才能恢复到版本 5？归档要多读哪一条来核对交界？")
    bridge = policy.bridge_receipt_gap
    if bridge is None:
        raise ValueError("需要 LAB-482")
    ring = ReceiptRing(3)
    rows = tuple((v, (2, "running", v)) for v in range(1, 7))
    for _, receipt in rows[:5]:
        ring.append(receipt)
    flow = case == "checkpoint-bridge-flow"
    calls = []

    def read(cursor, limit):
        calls.append(("ring", cursor, limit))
        if not flow:
            return "data", 5, rows[2:5]
        if policy.read_receipt_ring is None:
            raise ValueError("需要 LAB-481")
        return policy.read_receipt_ring(ring, cursor, limit)

    def archive(first, last):
        calls.append(("archive", first, last))
        ring.append(rows[5][1])
        return iter(rows[1:3] if flow else (rows[1], (3, (2, "done", 3))))

    result = bridge(1, 5, 3, read, archive)
    if calls != [("ring", 2, 3), ("archive", 2, 3)]:
        raise ValueError("先复制内存回执，再补缺并核对版本 3")
    if flow:
        if result != ("ok", rows[1:5]):
            raise ValueError("恢复到原定版本 5，版本 6 留给下一轮")
        return ("已连续恢复版本 2 到 5。版本 3 只交付一次，版本 6 留给下一轮。",)
    if result != ("conflict", ()):
        raise ValueError("版本 3 的两份回执不同，不得交付")
    return ("版本 3 一份仍在运行，一份已完成。停止合并，消费进度仍为 1。",)


RECEIPT_RECORD = Struct(">QQBQ")


def receipt_block_scene(policy, case):
    if case == "checkpoint-block-demo":
        return ("归档保存版本 1 到 4，只请求版本 2、3。版本 3 与内存一致，但版本 1 有一个字节改变。",
                "若只对请求切片做检查，能发现这次损坏吗？")
    decode = policy.decode_receipt_block
    if decode is None:
        raise ValueError("需要 LAB-483")
    block = b"".join(RECEIPT_RECORD.pack(v, 2, 0, v) for v in range(1, 5))
    checksum = zlib.crc32(block)
    if case == "checkpoint-block-corrupt":
        if decode(block, 1, 4, checksum, 2, 3) != ((2, (2, "running", 2)), (3, (2, "running", 3))):
            raise ValueError("先确认完整块能正确返回版本 2、3")
        damaged = bytearray(block)
        damaged[RECEIPT_RECORD.size - 1] ^= 1
        try:
            decode(bytes(damaged), 1, 4, checksum, 2, 3)
        except ValueError:
            return ("请求范围外的版本 1 已损坏，拒绝交付整块。",)
        raise ValueError("必须用清单校验整块数据")
    bridge = policy.bridge_receipt_gap
    if bridge is None:
        raise ValueError("需要 LAB-482")
    rows = tuple((v, (2, "running", v)) for v in range(1, 6))
    calls = []

    def archive(first, last):
        calls.append((first, last))
        return iter(decode(block, 1, 4, checksum, first, last))

    result = bridge(1, 5, 3, lambda cursor, limit: ("data", 5, rows[2:]), archive)
    if calls != [(2, 3)] or result != ("ok", rows[1:]):
        raise ValueError("核对归档切片与内存首条重叠的版本")
    return ("校验四条归档记录，取出版本 2、3，与内存合并后连续交付版本 2 到 5。",)


def receipt_index_scene(policy, case):
    if case == "checkpoint-index-demo":
        return ("请求版本 3 到 5。甲块保存 1 到 3，乙块保存 4 到 6。",
                "哪些记录需要校验，哪些可以交付？若乙块从版本 5 开始呢？")
    locate = policy.locate_receipt_blocks
    if locate is None:
        raise ValueError("需要 LAB-484")
    gap = case == "checkpoint-index-gap"
    blocks = {}
    index = []
    for key, base in (("z", 1), ("a", 5 if gap else 4)):
        block = b"".join(RECEIPT_RECORD.pack(v, 2, 0, v) for v in range(base, base + 3))
        blocks[key] = block
        index.append((key, base, 3, zlib.crc32(block)))
    plan = locate(len(index), index.__getitem__, 3, 5)
    if gap:
        if plan is not None:
            raise ValueError("版本 4 缺失，不应交付部分计划")
        return ("索引显示版本 4 缺失，未解码任何块。",)
    if plan != ((*index[0], 3, 3), (*index[1], 4, 5)):
        raise ValueError("保留整块元数据，单独标出各块交付范围")
    decode = policy.decode_receipt_block
    if decode is None:
        raise ValueError("需要 LAB-483")
    delivered = []
    for key, base, count, checksum, first, last in plan:
        delivered.extend(decode(blocks[key], base, count, checksum, first, last))
    if delivered != [(v, (2, "running", v)) for v in (3, 4, 5)]:
        raise ValueError("跨块交付必须连续且无重复")
    return ("两块共校验六条记录，按顺序交付版本 3、4、5。",)


class ReceiptArchive:
    """发布整份索引及对应的不可变字节块，代次从 1 开始。"""

    def __init__(self, index, blocks):
        self.lock = Lock()
        self.images = {}
        self.readers = {}
        self.current = 0
        self.publish(index, blocks)

    def publish(self, index, blocks):
        image = tuple(index), MappingProxyType(dict(blocks))
        with self.lock:
            previous = self.current
            self.current += 1
            self.images[self.current] = image
            if previous and previous not in self.readers:
                del self.images[previous]


def archive_pin_scene(policy, case):
    if case == "checkpoint-pin-demo":
        return ("读者按第 1 代索引找到块 a，发布者随即用同名块发布第 2 代。",
                "按当前代次取块会读到哪份内容？何时才可删除第 1 代？")
    pin = policy.pin_receipt_archive
    if pin is None:
        raise ValueError("需要 LAB-485")
    old = RECEIPT_RECORD.pack(1, 2, 0, 3)
    new = RECEIPT_RECORD.pack(1, 2, 1, 5)
    store = ReceiptArchive((("a", 1, 1, zlib.crc32(old)),), {"a": old})
    with pin(store) as generation:
        if store.lock.locked() or generation != 1 or store.readers != {1: 1}:
            raise ValueError("登记读者后先释放发布锁")
        index = store.images[generation][0]
        key = "a"
        if case == "checkpoint-pin-flow":
            locate = policy.locate_receipt_blocks
            if locate is None:
                raise ValueError("需要 LAB-484")
            plan = locate(len(index), index.__getitem__, 1, 1)
            if plan != ((*index[0], 1, 1),):
                raise ValueError("先按旧索引定位目标块")
            key = plan[0][0]
        store.publish((("a", 1, 1, zlib.crc32(new)),), {"a": new})
        if generation not in store.images or store.images[generation][1][key] != old:
            raise ValueError("读取结束前必须保留同代正文")
    if store.readers or set(store.images) != {2} or store.images[2][1]["a"] != new:
        raise ValueError("最后一位读者退出后仅保留当前代次")
    return ("读者取到第 1 代的运行进度，退出后旧块回收。第 2 代的完成回执仍可读取。",)


def archive_stream_scene(policy, case):
    if case == "checkpoint-stream-demo":
        return ("归档第 1 代有 a、b 两块。读完 a 的第一条后，发布者切换到第 2 代。",
                "若继续读 b，应该选哪一代？若立即停止，应该按什么顺序释放资源？")
    stream = policy.stream_receipt_archive
    if stream is None:
        raise ValueError("需要 LAB-486")
    flow = case == "checkpoint-stream-flow"
    blocks = {"a": RECEIPT_RECORD.pack(1, 2, 0, 1), "b": RECEIPT_RECORD.pack(2, 2, 0, 2)}
    index = tuple((key, v, 1, zlib.crc32(blocks[key])) for v, key in enumerate(blocks, 1))
    store = ReceiptArchive(index, blocks)
    events = []

    @contextmanager
    def sample_pin():
        events.append("pin")
        try:
            yield 1
        finally:
            events.append("release")

    @contextmanager
    def block(generation, key):
        events.append("open " + key)
        try:
            version, task, _, fee = RECEIPT_RECORD.unpack(store.images[generation][1][key])
            yield iter(((version, (task, "running", fee)),))
        finally:
            events.append("close " + key)

    pin = sample_pin
    if flow:
        if policy.pin_receipt_archive is None:
            raise ValueError("需要 LAB-485")
        pin = lambda: policy.pin_receipt_archive(store)

    def keys(generation):
        return (meta[0] for meta in store.images[generation][0])

    with closing(stream(pin, keys, block)) as reader:
        if next(reader, None) != (1, (2, "running", 1)) or events[-1:] != ["open a"]:
            raise ValueError("首次暂停时只应打开第一块")
        if flow:
            if store.lock.locked() or store.readers != {1: 1}:
                raise ValueError("暂停时保留读者登记并释放发布锁")
            replacement = RECEIPT_RECORD.pack(2, 2, 0, 9)
            store.publish((("b", 2, 1, zlib.crc32(replacement)),), {"b": replacement})
            if tuple(reader) != ((2, (2, "running", 2)),):
                raise ValueError("第二块必须来自原代次")
    if flow:
        if events != ["open a", "close a", "open b", "close b"] or set(store.images) != {2} or store.readers:
            raise ValueError("逐块释放资源，结束后回收旧代次")
        return ("发布后仍从第 1 代读取 b，遍历结束后回收旧代次。",)
    if events != ["pin", "open a", "close a", "release"]:
        raise ValueError("提前停止应先关闭 a，再释放代次，不打开 b")
    return ("只读一条，关闭 a 后释放代次，未打开 b。",)


def multi_receipt_scene(policy, case):
    if case == "checkpoint-multi-demo":
        return ("甲有版本 1、3，乙有版本 2、3，丙有版本 3、5。",
                "若丙的版本 3 与甲乙不同，哪些版本还能交付？")
    merge = policy.merge_receipt_streams
    if merge is None:
        raise ValueError("需要 LAB-487")
    rows = tuple((v, (2, "running", v)) for v in (1, 2, 3, 5))
    flow = case == "checkpoint-multi-flow"
    third = rows[2] if flow else (3, (2, "done", 3))
    data = {"a": (rows[0], rows[2]), "b": (rows[1], rows[2]), "c": (third, rows[3])}
    active = set()

    @contextmanager
    def pin():
        yield 1

    @contextmanager
    def block(generation, key):
        active.add(key)
        try:
            yield iter(data[key])
        finally:
            active.remove(key)

    def source(key):
        if not flow:
            return (row for row in data[key])
        if policy.stream_receipt_archive is None:
            raise ValueError("需要 LAB-486")
        return policy.stream_receipt_archive(pin, lambda g: iter((key,)), block)

    factories = tuple(lambda key=key: source(key) for key in data)
    with closing(merge(factories)) as reader:
        if (next(reader, None), next(reader, None)) != rows[:2]:
            raise ValueError("先按版本交付无争议的两条回执")
        if flow:
            if active != set(data) or tuple(reader) != rows[2:] or active:
                raise ValueError("核对三路归档的重叠版本与资源释放")
            return ("三路合并后交付版本 1、2、3、5。版本 3 只出现一次。",)
        try:
            next(reader)
        except ValueError:
            return ("版本 1、2 已交付。版本 3 有冲突，停止归并。",)
        raise ValueError("不能用多数票消除版本 3 的内容分歧")


def receipt_fanin_scene(policy, case):
    if case == "checkpoint-fanin-demo":
        return ("四路归档分别有 6、1、2、1 条记录。每次最多打开三路输入。",
                "分别尝试先合并最小的两路和三路，哪些记录会被读两次？")
    plan = policy.plan_receipt_merges
    if plan is None:
        raise ValueError("需要 LAB-488")
    weights = (6, 1, 2, 1)
    result = plan(weights, 3)
    if result != (12, ((1, 3), (2, 4, 0))):
        raise ValueError("检查首轮路数、同大小时的编号顺序和中间结果的重复读取")
    if case == "checkpoint-fanin-plan":
        return ("先合并两路的累计费用为 12，先合并三路则为 14。",)
    merge = policy.merge_receipt_streams
    if merge is None:
        raise ValueError("需要 LAB-487")
    rows = tuple((v, (2, "running", v)) for v in range(1, 8))
    pending = {0: rows[:6], 1: rows[6:], 2: rows[5:], 3: rows[6:]}
    actual = 0
    for i, step in enumerate(result[1]):
        inputs = [pending.pop(key) for key in step]
        actual += sum(map(len, inputs))
        sources = tuple(lambda group=group: (row for row in group) for group in inputs)
        with closing(merge(sources)) as reader:
            output = tuple(reader)
        if output != (rows[6:] if i == 0 else rows):
            raise ValueError("检查每一步的归并顺序与重复版本")
        pending[len(weights) + i] = output
    return (f"计划按 12 条估算。首轮去重后两轮实际输入共 {actual} 条，最终保留 7 个版本。",)


def receipt_quota_scene(policy, case):
    if case == "checkpoint-quota-demo":
        return ("首轮去重后临时块占 1，下一轮还要读取两个原件，大小分别为 2 和 6。",
                "新输出最多占 9。临时盘总额度为 9 时，能否安全开始写入？")
    execute = policy.execute_receipt_merges
    if execute is None:
        raise ValueError("需要 LAB-489")
    weights = (6, 1, 2, 1)
    steps = ((1, 3), (2, 4, 0))
    flow = case == "checkpoint-quota-flow"
    if flow:
        if policy.plan_receipt_merges is None:
            raise ValueError("需要 LAB-488")
        plan = policy.plan_receipt_merges(weights, 3)
        if plan != (12, steps):
            raise ValueError("先核对归并计划和中间编号")
        steps = plan[1]
    events = []

    def write(key, inputs, reserve):
        events.append((key, inputs, reserve))
        return {4: 1, 5: 7}[key]

    result = execute(weights, steps, 10 if flow else 9, write, lambda key: events.append(("drop", key)))
    expected = [(4, (1, 3), 2)]
    if flow:
        expected.append((5, (2, 4, 0), 9))
    expected.append(("drop", 4))
    if events != expected or result != ((5, 7, 10) if flow else None):
        raise ValueError("核对写入时的峰值占用、回收顺序和最终输出归属")
    if flow:
        return ("额度 10 恰好够用。临时块 4 已回收，输出 5 实际占 7。",)
    return ("额度 9 不足，未开始第二次写入，已回收临时块 4。",)


def receipt_sweep_scene(policy, case):
    if case == "checkpoint-sweep-demo":
        return ("两次扫描中块 4 都空闲，但代次从 1 变为 2。块 6 始终空闲且同代，"
                "扫描后被读者占用。哪些块可以尝试回收？哪些能删掉？",)
    sweep = policy.sweep_receipt_blocks
    if sweep is None:
        raise ValueError("需要 LAB-490")
    calls = []
    if case == "checkpoint-sweep-race":
        old = ((4, 1, False), (6, 3, False), (8, 1, False))
        new = ((8, 1, False), (4, 2, False), (6, 3, False))

        def remove(key, generation):
            calls.append((key, generation))
            return (key, generation) == (8, 1)

        if sweep(old, new, remove) != ((8, 1),) or calls != [(6, 3), (8, 1)]:
            raise ValueError("检查换代过滤、抢占失败后的执行顺序和删除结果")
        return ("块 4 已换代，块 6 被抢占，仅删除块 8。",)

    execute = policy.execute_receipt_merges
    if execute is None:
        raise ValueError("需要 LAB-489")
    blocks = {}
    pending = []

    def write(key, inputs, reserve):
        blocks[key] = 1
        return {4: 1, 5: 7}[key]

    result = execute((6, 1, 2, 1), ((1, 3), (2, 4, 0)), 10, write, pending.append)
    if result != (5, 7, 10) or pending != [4] or blocks != {4: 1, 5: 1}:
        raise ValueError("检查归并输出和待回收队列")
    pending.clear()  # 模拟发布后崩溃，丢失尚未执行的删除请求
    published = result[0]
    scan = tuple((key, gen, key == published) for key, gen in blocks.items())

    def reclaim(key, generation):
        calls.append((key, generation))
        if key == published or blocks.get(key) != generation:
            return False
        del blocks[key]
        return True

    deleted = sweep(scan, scan, reclaim)
    if calls != [(4, 1)] or deleted != ((4, 1),) or blocks != {5: 1}:
        raise ValueError("应仅回收遗留块 4，保留已发布块 5")
    return ("重启后回收遗留块 4，已发布块 5 仍可读。",)


def receipt_block_store():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE receipt_block(block_id INTEGER PRIMARY KEY, generation INTEGER NOT NULL);
        CREATE TABLE receipt_pin(block_id INTEGER, generation INTEGER, owner TEXT,
                                 PRIMARY KEY(block_id, generation, owner));
        INSERT INTO receipt_block VALUES (4, 2), (6, 3), (8, 3);
        INSERT INTO receipt_pin VALUES (6, 3, 'A'), (6, 3, 'B'), (8, 2, 'C');
        BEGIN;
    """)
    return db


def receipt_delete_scene(policy, case):
    if case == "checkpoint-delete-demo":
        return ("扫描到 4/1、6/3、8/3 空闲。删除前 4 已换到第 2 代，6/3 新增两位读者，"
                "8 只有第 2 代的登记。哪些删除请求能影响一行？",)
    remove = policy.remove_idle_receipt
    if remove is None:
        raise ValueError("需要 LAB-491")
    with closing(receipt_block_store()) as db:
        calls = []

        def attempt(key, gen):
            result = remove(db, key, gen)
            calls.append((key, gen, result))
            return result

        if case == "checkpoint-delete-flow":
            sweep = policy.sweep_receipt_blocks
            if sweep is None:
                raise ValueError("需要 LAB-490")
            scan = ((8, 3, False), (6, 3, False), (4, 1, False))
            if sweep(scan, scan, attempt) != ((8, 3),):
                raise ValueError("回收报告应只包含实际删除的 8/3")
        else:
            attempt(4, 1)
            attempt(6, 3)
            attempt(8, 3)
        if calls != [(4, 1, False), (6, 3, False), (8, 3, True)]:
            raise ValueError("检查代次与登记匹配范围")
        query = "SELECT * FROM receipt_block ORDER BY block_id"
        if not db.in_transaction or db.execute(query).fetchall() != [(4, 2), (6, 3)]:
            raise ValueError("应在调用方事务内仅删除 8/3")
        db.rollback()
        if db.execute(query).fetchall() != [(4, 2), (6, 3), (8, 3)]:
            raise ValueError("调用方回滚后应恢复全部块")
        return ("仅删除 8/3，调用方回滚后恢复全部三个块。",)


def receipt_batchpin_scene(policy, case):
    if case == "checkpoint-batchpin-demo":
        return ("读者 C 已登记 8/2，但块 8 现在是第 3 代。请求 4/2 和 8/2 时，"
                "能否沿用旧登记？若整批失败，4/2 应留下引用吗？",)
    pin = policy.pin_receipt_batch
    if pin is None:
        raise ValueError("需要 LAB-492")
    with closing(receipt_block_store()) as db:
        query = "SELECT * FROM receipt_pin ORDER BY block_id, generation, owner"
        before = db.execute(query).fetchall()
        if case == "checkpoint-batchpin-stale":
            if pin(db, "C", ((4, 2), (8, 2))) is not None or db.execute(query).fetchall() != before:
                raise ValueError("旧登记不能证明块仍存在，整批失败不能留下部分登记")
            if not db.in_transaction:
                raise ValueError("应保留调用方事务")
            return ("8/2 已换代，4/2 未留下新登记，原登记保持不变。",)
        remove = policy.remove_idle_receipt
        if remove is None:
            raise ValueError("需要 LAB-491")
        if remove(db, 8, 3) is not True or pin(db, "D", ((4, 2), (8, 3))) is not None:
            raise ValueError("先回收再登记时应拒绝包含缺块的批次")
        if db.execute(query).fetchall() != before:
            raise ValueError("缺块后遗留部分登记")
        if pin(db, "D", ((4, 2), (6, 3))) != ((4, 2), (6, 3)):
            raise ValueError("其他读者的引用不妨碍共享")
        if remove(db, 4, 2) is not False or not db.in_transaction:
            raise ValueError("先登记再回收时应保留读者正在使用的块和外层事务")
        if (db.execute(query).fetchall() != sorted(before + [(4, 2, "D"), (6, 3, "D")])
                or db.execute("SELECT * FROM receipt_block ORDER BY block_id").fetchall()
                != [(4, 2), (6, 3)]):
            raise ValueError("块或登记清单不符")
        return ("先回收 8/3，首次登记整批失败。改读 4/2 和 6/3 后，4/2 受到保护。",)


def receipt_unpin_scene(policy, case):
    if case == "checkpoint-unpin-demo":
        return ("甲新增 4/2、8/3，乙复用 8/3。两者还共用外部登记的 6/3。"
                "甲先退出，乙后退出，每次能释放什么？",)
    plan = policy.plan_receipt_unpins
    if plan is None:
        raise ValueError("需要 LAB-493")
    first = ((4, 2), (8, 3), (6, 3))
    second = ((6, 3), (8, 3), (8, 3))
    expected = ((), (), ((4, 2),), ((8, 3),))
    with closing(receipt_block_store()) as db:
        query = "SELECT * FROM receipt_pin ORDER BY block_id, generation, owner"
        before = db.execute(query).fetchall()
        if case == "checkpoint-unpin-flow":
            pin = policy.pin_receipt_batch
            if pin is None:
                raise ValueError("需要 LAB-492")
            added = pin(db, "A", first), pin(db, "A", second)
            if added != (first[:2], ()):
                raise ValueError("检查同一读者两次申请的新增登记")
        else:
            added = first[:2], ()
            db.execute("INSERT INTO receipt_pin VALUES (4, 2, 'A'), (8, 3, 'A')")
        events = (("甲", first, added[0]), ("乙", second, added[1]),
                  ("甲", None, ()), ("乙", None, ()))
        releases = plan(events)
        if releases != expected:
            raise ValueError("检查最后使用者和外部登记，甲退出时乙仍需要 8/3")
        for index, batch in enumerate(releases[2:]):
            db.executemany("DELETE FROM receipt_pin WHERE block_id=? AND generation=? AND owner='A'",
                           batch)
            remaining = before if index else sorted(before + [(8, 3, "A")])
            if db.execute(query).fetchall() != remaining:
                raise ValueError("释放后的读者登记与活跃任务不符")
        return ("甲退出释放 4/2，乙退出释放 8/3，外部登记 6/3 保留。",)


def receipt_grace_scene(policy, case):
    if case == "checkpoint-grace-demo":
        return ("时刻 2 释放 4/2 和 8/3，宽限期为 3。时刻 5 再次申请 4/2，"
                "时刻 6 又释放它。旧定时器能注销哪些登记？",)
    defer = policy.defer_receipt_unpins
    if defer is None:
        raise ValueError("需要 LAB-494")
    a, b = (4, 2), (8, 3)
    tasks = (("甲", (a, b), (a, b)), ("乙", (a,), ()), ("甲", None, ()),
             ("乙", None, ()), ("丙", (a,), (a,)), ("丙", None, ()))
    expected = ((), (), (b,), (a,), (), (a,))
    releases = expected
    if case == "checkpoint-grace-flow":
        plan = policy.plan_receipt_unpins
        if plan is None:
            raise ValueError("需要 LAB-493")
        releases = plan(tasks)
        if releases != expected:
            raise ValueError("检查甲乙共享块的逻辑释放时刻")
    times = (0, 1, 2, 2, 5, 6)
    events = tuple((time, task[2], batch)
                   for time, task, batch in zip(times, tasks, releases, strict=True))
    if defer(events, 3) != ((5, 8, 3), (9, 4, 2)):
        raise ValueError("截止时刻的重新申请应取消 4/2 的旧定时器")
    if defer(events, 2) != ((4, 4, 2), (4, 8, 3), (8, 4, 2)):
        raise ValueError("宽限期缩短后，两轮登记都需要注销")
    return ("宽限期为 3 时注销两次，4/2 复用到时刻 9。缩短为 2 时注销三次。",)


def receipt_tune_scene(policy, case):
    if case == "checkpoint-tune-demo":
        return ("4/2 的两段复用间隔为 2 和 5，8/3 的一段为 2，最后两块都释放。"
                "每单位空闲费分别为 1 和 2，每次注销费 10。比较宽限期 0、2、5 的总成本。",)
    choose = policy.choose_receipt_grace
    if choose is None:
        raise ValueError("需要 LAB-495")
    a, b = (4, 2), (8, 3)
    events = ((0, (a, b), ()), (1, (), (a, b)), (3, (a, b), ()),
              (4, (), (a, b)), (9, (a,), ()), (10, (), (a,)))
    rates = {a: 1, b: 2}
    if choose(events, rates, 7, 10) != (0, 35, 5):
        raise ValueError("总成本相同时应选择更短的宽限期")
    result = choose(events, rates, 10, 10)
    if result != (2, 44, 3):
        raise ValueError("检查相同复用间隔、空闲费率和末次释放成本")
    if case == "checkpoint-tune-flow":
        defer = policy.defer_receipt_unpins
        if defer is None:
            raise ValueError("需要 LAB-494")
        schedule = defer(events, result[0])
        if schedule != ((6, 4, 2), (6, 8, 3), (12, 4, 2)):
            raise ValueError("按所选宽限期回放时注销时间表不符")
        return ("宽限期 2，时刻 6 注销两块，时刻 12 再注销一块。空闲费 14，注销费 30。",)
    return ("注销单价从 7 升到 10，最优宽限期从 0 变为 2，总成本分别为 35 和 44。",)


def receipt_backtest_batches(gaps):
    block = ((4, 2),)
    batches = []
    for index, gap in enumerate(gaps):
        t = 30 * index
        batches.append(((t, block, ()), (t + 1, (), block),
                        (t + 1 + gap, block, ()), (t + 2 + gap, (), block)))
    return tuple(batches)


def receipt_backtest_scene(policy, case):
    if case == "checkpoint-backtest-demo":
        return ("每批释放同一块两次，中间复用间隔依次为 2、8、2、2。"
                "空闲单价 1，注销费 10。只看上一批选宽限期，哪一批会比立即注销更贵？",)
    run = policy.backtest_receipt_grace
    if run is None:
        raise ValueError("需要 LAB-496")
    batches = receipt_backtest_batches((2, 8, 2, 2))
    rates = {(4, 2): 1}
    seen = []

    def choose(history):
        index = len(seen)
        if index >= 3 or history != batches[index]:
            raise ValueError("调参只能读取上一批事件")
        seen.append(history)
        if case == "checkpoint-backtest-shift":
            return (2, 0, 2)[index]
        if policy.choose_receipt_grace is None:
            raise ValueError("需要 LAB-495")
        return policy.choose_receipt_grace(history, rates, 10, 10)[0]

    rows = run(batches, 1, rates, 10, choose)
    if len(seen) != 3 or rows != ((1, 2, 24, 20), (2, 0, 20, 20), (3, 2, 14, 20)):
        raise ValueError("检查调参次数、当前批成本和零宽限期基线")
    return ("首个评估批多花 4，最后一批节省 6，三批合计 58，基线 60。",)


def receipt_overrun_scene(policy, case):
    if case == "checkpoint-overrun-demo":
        return ("第 1 至 7 批相对基线的差额为 +4、−6、+4、+4、−6、−6、−6。"
                "合计节省 12。若检查连续 2 至 4 批，哪段超支最多？",)
    find = policy.find_receipt_overrun
    if find is None:
        raise ValueError("需要 LAB-497")
    if case == "checkpoint-overrun-gap":
        rows = ((1, 2, 24, 20), (2, 2, 14, 20), (3, 2, 24, 20),
                (5, 2, 24, 20), (6, 2, 14, 20), (7, 2, 14, 20))
        if find(iter(rows), 2, 4) != (1, 3, 2):
            raise ValueError("缺少第 4 批，不能连接第 3 和第 5 批")
        return ("第 4 批缺失，第 1 至 3 批合计超支 2。",)
    run = policy.backtest_receipt_grace
    if run is None:
        raise ValueError("需要 LAB-496")
    batches = receipt_backtest_batches((2, 8, 2, 8, 8, 2, 2, 2))
    rows = run(batches, 1, {(4, 2): 1}, 10, lambda history: 2)
    expected = tuple((i, 2, cost, 20) for i, cost in enumerate((24, 14, 24, 24, 14, 14, 14), 1))
    if rows != expected:
        raise ValueError("检查固定宽限期 2 的逐批回测结果")
    if find(iter(rows), 2, 4) != (3, 4, 8):
        raise ValueError("检查第 3 至 4 批的累计差额")
    return ("整体节省 12，但第 3 至 4 批合计超支 8。",)


def receipt_attribution_scene(policy, case):
    if case == "checkpoint-attribution-demo":
        return ("第 3 批中 4/2 多花 8，8/3 节省 4。第 4 批中 4/2 多花 2，"
                "6/1 多花 2。榜首的金额为何超过两批合计的净超支？",)
    attribute = policy.attribute_receipt_overrun
    if attribute is None:
        raise ValueError("需要 LAB-498")
    rows = ((2, 2, 14, 20), (3, 2, 24, 20), (4, 2, 24, 20), (5, 2, 14, 20))
    details = ((4, 6, 1, 12, 10), (3, 8, 3, 6, 10),
               (4, 4, 2, 12, 10), (3, 4, 2, 18, 10))
    span = (3, 4, 8)
    if case == "checkpoint-attribution-offset":
        try:
            attribute(span, iter(rows), iter(details + ((3, 7, 1, 1, 1),)), 1)
        except ValueError:
            pass
        else:
            raise ValueError("实际与基线同时多记 1，差额相同也应拒绝")
    else:
        find = policy.find_receipt_overrun
        if find is None:
            raise ValueError("需要 LAB-497")
        span = find(iter(rows), 2, 4)
        if span != (3, 4, 8):
            raise ValueError("检查第 3 至 4 批的超支区间")
    if attribute(span, iter(rows), iter(details), 1) != (((4, 2, 10),), 2, 4):
        raise ValueError("检查跨批净额、未上榜超支与节省额")
    return ("4/2 多花 10，其他块多花 2，抵扣节省的 4，净超支 8。",)


def receipt_ranking_details():
    return ((4, 6, 1, 15, 10), (3, 8, 3, 1, 10), (4, 4, 2, 12, 10),
            (3, 4, 2, 18, 10), (4, 8, 3, 18, 10), (3, 6, 1, 11, 10))


def receipt_leaveout_scene(policy, case):
    if case == "checkpoint-leaveout-demo":
        return ("块 4/2、6/1、8/3 在第 3 批的差额分别为 +8、+1、−9，"
                "第 4 批为 +2、+5、+8。各排除一批后，谁排第一？",)
    probe = policy.probe_receipt_leader
    if probe is None:
        raise ValueError("需要 LAB-499")
    details = receipt_ranking_details()
    leader = (4, 2, 10)
    if case == "checkpoint-leaveout-flow":
        attribute = policy.attribute_receipt_overrun
        if attribute is None:
            raise ValueError("需要 LAB-498")
        rows = ((3, 2, 30, 30), (4, 2, 45, 30))
        report = attribute((3, 4, 15), iter(rows), iter(details), 1)
        if report != ((leader,), 6, 1):
            raise ValueError("先核对全区间榜首、榜外超支与节省额")
        leader = report[0][0]
    if probe(leader, iter(details)) != ((3, (8, 3, 8)),):
        raise ValueError("逐批独立排除，检查原本净节省的块和仅金额变化的榜首")
    return ("排除第 3 批后，8/3 从净节省 1 变为超支 8 并登顶。排除第 4 批后仍由 4/2 领先。",)


def receipt_diagnose_scene(policy, case):
    if case == "checkpoint-diagnose-demo":
        return ("版本 7 的最大超支在第 1 至 2 批，查询明细时已更新到版本 8。"
                "两版总额相同，能否只重查旧区间的明细？",)
    run_receipt_diagnosis(policy, case == "checkpoint-diagnose-flow")
    return ("版本 8 的第 3 至 4 批超支 15，榜首为 4/2，排除第 3 批后由 8/3 领先。",)


def run_receipt_diagnosis(policy, integrated):
    diagnose = policy.diagnose_receipt_cost
    if diagnose is None:
        raise ValueError("需要 LAB-500")
    old = ((1, 2, 30, 30), (2, 2, 45, 30))
    new = ((3, 2, 30, 30), (4, 2, 45, 30))
    details = receipt_ranking_details()
    report = (((4, 2, 10),), 6, 1)
    changes = ((3, (8, 3, 8)),)
    calls = []

    def summary():
        first = not calls
        calls.append("summary")
        return (7, iter(old)) if first else (8, iter(new))

    def load(start, end):
        calls.append((start, end))
        return 8, iter(details if start == 3 else ())

    def find(rows, low, high):
        return (1, 2, 15) if tuple(rows) == old else (3, 4, 15)

    def attribute(span, rows, items, k):
        if (span, tuple(rows), tuple(items), k) != ((3, 4, 15), new, details, 1):
            raise ValueError("归因需要同版完整输入")
        return report

    def probe(leader, items):
        if leader != report[0][0] or tuple(items) != details:
            raise ValueError("稳定性检查需要重放明细")
        return changes

    if integrated:
        find = policy.find_receipt_overrun
        attribute = policy.attribute_receipt_overrun
        probe = policy.probe_receipt_leader
        if None in (find, attribute, probe):
            raise ValueError("需要 LAB-497 至 499")
    result = diagnose(summary, load, find, attribute, probe, 2)
    if calls != ["summary", (1, 2), "summary", (3, 4)] or result != (8, (3, 4, 15), report, changes):
        raise ValueError("版本变化后应重新定位区间，仅交付同版诊断")
    return result


def receipt_verdict_scene(policy, case):
    if case == "checkpoint-verdict-demo":
        return ("全区间榜首 4/2 超支 10。换榜记录只写了排除第 3 批后的新榜首。"
                "排除第 4 批后，能否确认 4/2 仍领先？能否确认它仍超支 10？",)
    verify = policy.verify_receipt_claims
    if verify is None:
        raise ValueError("需要 LAB-501")
    diagnosis = (8, (3, 4, 15), (((4, 2, 10),), 6, 1), ((3, (8, 3, 8)),))
    if case == "checkpoint-verdict-flow":
        diagnosis = run_receipt_diagnosis(policy, False)
    claims = ((8, 4, (4, 2), None), (8, 4, (4, 2), 10), (8, 3, (4, 2), None),
              (8, 3, (8, 3), 8), (7, None, (4, 2), 10))
    expected = ("supported", "unknown", "contradicted", "supported", "unknown")
    if verify(diagnosis, claims) != expected:
        raise ValueError("请分别核验版本、榜首身份和金额，未换榜不能证明金额不变")
    return ("排除第 4 批后仍由 4/2 领先，金额未知。版本 8 的报告无法核验版本 7 的断言。",)


def receipt_refine_scene(policy, case):
    if case == "checkpoint-refine-demo":
        return ("榜首总额 10。第 3 批已查完且没有非零明细，第 4 批未查完。"
                "两批分别排除后都未换榜，哪一条‘金额仍为 10’可以确认？",)
    refine = policy.refine_receipt_claims
    if refine is None:
        raise ValueError("需要 LAB-502")
    report = (8, (3, 5, 10), (((4, 2, 10),), 0, 0), ())
    a = (4, 2)
    claims = ((8, 5, a, 6), (8, 3, a, 10), (8, 4, a, 10),
              (8, 5, a, 10), (7, 5, a, 6), (8, None, a, 10))
    prior = ("unknown",) * 5 + ("supported",)
    if case == "checkpoint-refine-flow":
        verify = policy.verify_receipt_claims
        if verify is None:
            raise ValueError("需要 LAB-501")
        prior = verify(report, claims)
        if prior != ("unknown",) * 5 + ("supported",):
            raise ValueError("先核对报告能够直接支持的断言")
    calls = []

    def fetch(version, identity, batches):
        calls.append((version, identity, batches))
        return 8, (3, 5), ((5, 4),)

    result = refine(report, claims, prior, fetch)
    if calls != [(8, a, (5, 3, 4))]:
        raise ValueError("应按首次出现顺序合并同版补查")
    if result != ("supported", "supported", "unknown", "contradicted", "unknown", "supported"):
        raise ValueError("检查缺行含义、异版断言与同批不同金额")
    return ("一次补查核实三条断言，第 4 批未查完，版本 7 的断言也保留未知。",)


def receipt_shards_scene(policy, case):
    if case == "checkpoint-shards-demo":
        return ("每批都需要分片 0 和 1。第 3 批分别返回 +3 和 −3，第 4 批的分片 0 "
                "重复返回两次零。两批都收到两个包，哪一批可以确认零贡献？",)
    assemble = policy.assemble_receipt_shards
    if assemble is None:
        raise ValueError("需要 LAB-503")
    packets = ((8, 3, 1, -3), (8, 4, 0, 0), (8, 5, 1, 1), (8, 4, 0, 0),
               (7, 4, 1, 6), (8, 5, 0, 3), (8, 3, 0, 3), (8, 5, 0, 3))
    calls = []

    def fetch(version, identity, batches):
        calls.append((version, identity, batches))
        need = {batch: frozenset({0, 1}) for batch in batches}
        result = assemble(version, need, iter(packets))
        if result != (8, (5, 3), ((5, 4),)):
            raise ValueError("检查分片覆盖、重投去重和请求顺序")
        return result

    if case == "checkpoint-shards-repeat":
        fetch(8, (4, 2), (5, 3, 4))
        return ("第 5 批净贡献 4，第 3 批相抵为零，第 4 批缺分片 1。",)
    refine = policy.refine_receipt_claims
    if refine is None:
        raise ValueError("需要 LAB-502")
    report = (8, (3, 5, 10), (((4, 2, 10),), 0, 0), ())
    claims = ((8, 5, (4, 2), 6), (8, 3, (4, 2), 10), (8, 4, (4, 2), 10))
    result = refine(report, claims, ("unknown",) * 3, fetch)
    if calls != [(8, (4, 2), (5, 3, 4))] or result != ("supported", "supported", "unknown"):
        raise ValueError("一次补查后仅第 4 批的金额仍未知")
    return ("已核实第 5 和第 3 批的断言，第 4 批缺片，金额仍未知。",)


def receipt_routes_scene(policy, case):
    if case == "checkpoint-routes-demo":
        return ("四位路由键的三个前缀为 0、00、11，分别覆盖 8、4、4 个键。"
                "总数为 16，哪些键会被重复计入？哪些会遗漏？",)
    validate = policy.validate_receipt_routes
    if validate is None:
        raise ValueError("需要 LAB-504")
    if case == "checkpoint-routes-overlap":
        bad = ((5, 1, "0"), (5, 1, "00"), (5, 2, "11"))
        try:
            validate((5,), 4, iter(bad))
        except ValueError:
            pass
        else:
            raise ValueError("同一分片内的前缀重叠也应拒绝")
    routes = ((3, 7, ""), (5, 1, "10"), (5, 2, "11"), (5, 1, "0"))
    need = validate((5, 3), 4, iter(routes))
    if tuple(need.items()) != ((5, frozenset({1, 2})), (3, frozenset({7}))):
        raise ValueError("按请求顺序列出各批分片，同一分片只计一次")
    if case == "checkpoint-routes-overlap":
        return ("把 00 改为 10 后覆盖完整，第 5 批只需两个分片回包。",)
    assemble = policy.assemble_receipt_shards
    if assemble is None:
        raise ValueError("需要 LAB-503")
    packets = ((8, 3, 7, 0), (8, 5, 1, 6), (8, 5, 2, -2))
    if assemble(8, need, iter(packets)) != (8, (5, 3), ((5, 4),)):
        raise ValueError("检查按分片汇总的净贡献和完成顺序")
    return ("三个分片回包覆盖两批，第 5 批净贡献 4，第 3 批净贡献 0。",)


def receipt_route_pair():
    old = ((5, 2, "1"), (5, 1, "0"))
    new = ((5, 2, "01"), (5, 1, "10"), (5, 2, "11"), (5, 2, "00"))
    return old, new


def receipt_route_diff_scene(policy, case):
    if case == "checkpoint-route-diff-demo":
        return ("四位键原来按 0、1 分给分片 1、2。新版把 00、01、11 分给 2，"
                "把 10 分给 1。分片集合相同，哪些键换了归属？",)
    diff = policy.diff_receipt_routes
    if diff is None:
        raise ValueError("需要 LAB-505")
    old, new = receipt_route_pair()
    if case == "checkpoint-route-diff-flow":
        validate = policy.validate_receipt_routes
        if validate is None:
            raise ValueError("需要 LAB-504")
        for routes in (old, new):
            if validate((5,), 4, iter(routes)) != {5: frozenset({1, 2})}:
                raise ValueError("检查两版路由的必需分片集合")
    else:
        split = ((5, 1, "00"), (5, 1, "01"), (5, 2, "1"))
        if diff(4, iter(old), iter(split)) != ():
            raise ValueError("仅拆分规则时没有键换分片")
    if diff(4, iter(old), iter(new)) != ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4)):
        raise ValueError("合并同向兄弟前缀，保留反向迁移，跳过未变化的 11")
    return ("两版均使用分片 1 和 2。前缀 0 和 10 共覆盖 12 个换归属的键，未移动账单。",)


def receipt_volume_scene(policy, case):
    if case == "checkpoint-volume-demo":
        return ("16 个键中有 11 张账单，前缀 0 和 10 共 12 个键要换分片。"
                "每键最多一张，留在原地的 4 个键最多能容纳多少张？",)
    bound = policy.bound_receipt_moves
    if bound is None:
        raise ValueError("需要 LAB-506")
    moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
    if case == "checkpoint-volume-flow":
        diff = policy.diff_receipt_routes
        if diff is None:
            raise ValueError("需要 LAB-505")
        old, new = receipt_route_pair()
        plan = diff(4, iter(old), iter(new))
        if plan != moves:
            raise ValueError("请先检查路由变化的前缀")
        moves = plan
    counts = ((5, "", 11),)
    if bound(4, moves, counts) != (7, 11):
        raise ValueError("检查未迁移容量与整批账单总数")
    counts += ((5, "0", 6), (5, "110", 1))
    if bound(4, moves, counts) != (8, 10):
        raise ValueError("检查前缀 110 占用后剩余的容量")
    if bound(4, moves, counts + ((5, "11", 2),)) != (9, 9):
        raise ValueError("前缀 11 的统计已包含 110")
    return ("12 个键换分片。补充统计后，迁移量从 7 至 11 张缩小到 8 至 10 张，最终确定为 9 张。",)


def receipt_layout_scene(policy, case):
    if case == "checkpoint-layout-demo":
        return ("四位键中，前缀 110 应有一张账单。候选分布占用 [0,6)、[8,10)、"
                "[12,15)。总数 11，迁移量 8。前缀统计也吻合吗？",)
    verify = policy.verify_receipt_layout
    if verify is None:
        raise ValueError("需要 LAB-507")
    moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
    counts = ((5, "", 11), (5, "0", 6), (5, "110", 1))
    low, high = 8, 10
    if case == "checkpoint-layout-flow":
        bound = policy.bound_receipt_moves
        if bound is None:
            raise ValueError("需要 LAB-506")
        low, high = bound(4, moves, counts)
        if (low, high) != (8, 10):
            raise ValueError("检查嵌套统计下的迁移量上下界")
    else:
        forged = ((5, 0, 6), (5, 8, 10), (5, 12, 15))
        if verify(4, moves, counts, low, iter(forged)) is not False:
            raise ValueError("总数与迁移量吻合，但前缀 110 多了一张账单")
    minimum = ((5, 0, 6), (5, 8, 10), (5, 12, 13), (5, 14, 16))
    maximum = ((5, 0, 6), (5, 8, 13))
    for target, layout in ((low, minimum), (high, maximum)):
        if verify(4, moves, counts, target, iter(layout)) is not True:
            raise ValueError("应接受满足所有统计的端点分布")
    return ("两份分布都符合统计，分别需要迁移 8 张和 10 张账单。",)


def receipt_construct_scene(policy, case):
    if case == "checkpoint-construct-demo":
        return ("两批各有一张账单，每批可选键 0 至 3，只有 2、3 要迁移。"
                "总共迁移一张时，怎样让按批号排列的占用键序列最小？",)
    build = policy.build_receipt_layout
    if build is None:
        raise ValueError("需要 LAB-508")
    if case == "checkpoint-construct-order":
        moves = ((1, 1, 2, "1", 2), (2, 1, 2, "1", 2))
        layout = build(2, moves, ((2, "", 1), (1, "", 1)), 1)
        if layout != ((1, 0, 1), (2, 2, 3)):
            raise ValueError("按批号和占用键比较，第一批可以保留键 0")
        return ("第一批选键 0，第二批选键 2，恰好迁移一张。",)
    verify = policy.verify_receipt_layout
    if verify is None:
        raise ValueError("需要 LAB-507")
    moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
    counts = ((5, "", 11), (5, "0", 6), (5, "110", 1))
    layout = build(4, moves, counts, 9)
    if layout is None or verify(4, moves, counts, 9, iter(layout)) is not True:
        raise ValueError("迁移 9 张的候选分布未通过统计核验")
    if layout != ((5, 0, 6), (5, 8, 11), (5, 12, 13), (5, 14, 15)):
        raise ValueError("分布可行，仍需检查最小占用键序列和相邻区间合并")
    return ("已构造并核验四段占用区间，11 张账单中恰有 9 张需要迁移。",)


def receipt_count_scene(policy, case):
    if case == "checkpoint-count-demo":
        return ("两批各有一张账单，每批四个键中有两个要迁移。恰好一张迁移时，"
                "由哪一批承担？每种选择又有多少种键组合？",)
    count = policy.count_receipt_layouts
    if count is None:
        raise ValueError("需要 LAB-509")
    if case == "checkpoint-count-batches":
        moves = ((1, 1, 2, "1", 2), (2, 1, 2, "0", 2))
        if count(2, moves, ((2, "", 1), (1, "", 1))) != ((0, 4), (1, 8), (2, 4)):
            raise ValueError("应累加两种恰好迁移一张的跨批分配")
        return ("共 16 种分布，其中 8 种恰好迁移一张。",)
    build = policy.build_receipt_layout
    if build is None:
        raise ValueError("需要 LAB-508")
    moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
    counts = ((5, "", 11), (5, "0", 6), (5, "110", 1))
    histogram = count(4, moves, counts)
    if histogram != ((8, 336), (9, 448), (10, 56)):
        raise ValueError("检查嵌套统计下的三种迁移量及其分布数")
    target, ways = max(histogram, key=lambda item: item[1])
    if build(4, moves, counts, target) != ((5, 0, 6), (5, 8, 11), (5, 12, 13), (5, 14, 15)):
        raise ValueError("检查方案最多的迁移量对应的最小占用键序列")
    return (f"迁移 {target} 张有 {ways} 种分布，构造器只展示其中一份。",)


def receipt_capacity_scene(policy, case):
    if case == "checkpoint-capacity-demo":
        return ("840 种分布中有 56 种需要迁移 10 张，其余最多迁移 9 张。"
                "若这 56 种的权重都是其余的三倍，容量 9 还能把超限概率控制在 10% 以内吗？",)
    size = policy.size_receipt_capacity
    if size is None:
        raise ValueError("需要 LAB-510")
    histogram = ((8, 336), (9, 448), (10, 56))
    if case == "checkpoint-capacity-flow":
        count = policy.count_receipt_layouts
        if count is None:
            raise ValueError("需要 LAB-509")
        moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
        counts = ((5, "", 11), (5, "0", 6), (5, "110", 1))
        histogram = count(4, moves, counts)
        if histogram != ((8, 336), (9, 448), (10, 56)):
            raise ValueError("检查各迁移量的分布数")
    limit = Fraction(1, 10)
    if size(histogram, 1, limit) != (9, Fraction(1, 15), Fraction(3, 5)):
        raise ValueError("等权时要按方案数计算，并核对容量减一的风险")
    if size(histogram, 3, limit) != (10, Fraction(0), Fraction(3, 17)):
        raise ValueError("权重变化后要重新归一化并检查最小容量")
    return ("风险上限为 10%。等权时容量 9 足够，权重比可达 3 时容量 9 的最坏风险为 3/17，需预留 10。",)


def receipt_binomial_scene(policy, case):
    if case == "checkpoint-binomial-demo":
        return ("计划独立回放 5 次，容量 9，风险上界 1/15。收到的编号为 1、2、2、3、4，"
                "其中编号 2 两次都报告迁移 10 张。现在能做固定样本检验吗？",)
    test = policy.test_receipt_risk
    if test is None:
        raise ValueError("需要 LAB-511")
    capacity, risk = 9, Fraction(1, 15)
    if case == "checkpoint-binomial-flow":
        size = policy.size_receipt_capacity
        if size is None:
            raise ValueError("需要 LAB-510")
        recommendation = size(((8, 336), (9, 448), (10, 56)), 1, Fraction(1, 10))
        if recommendation != (9, Fraction(1, 15), Fraction(3, 5)):
            raise ValueError("检查等权模型给出的容量与风险")
        capacity, risk, _ = recommendation
    plan = (1, 2, 3, 4, 5)
    observed = ((1, 8), (2, 10), (2, 10), (3, 9), (4, 8))
    alpha = Fraction(1, 20)
    if test(capacity, risk, alpha, plan, iter(observed)) is not None:
        raise ValueError("编号 2 重投不能补足编号 5")
    result = test(capacity, risk, alpha, plan, iter((*observed, (5, 10))))
    if result != (2, Fraction(29471, 759375), True):
        raise ValueError("按模型风险计算至少两次超限的概率，检查是否包含边界")
    return ("5 次独立回放中 2 次超限，单侧 p 值约 0.0388，在 5% 显著性水平下拒绝风险上界假设。",)


def receipt_stops_scene(policy, case):
    if case == "checkpoint-stops-demo":
        return ("每次独立回放超限概率为 1/2。第 2 次累计超限 2 次就停，否则第 5 次"
                "累计至少 4 次超限才停。哪些路径会被两个固定样本检验重复计入？",)
    audit = policy.audit_receipt_stops
    if audit is None:
        raise ValueError("需要 LAB-512")
    risk, alpha = Fraction(1, 2), Fraction(1, 4)
    looks = ((2, 2), (5, 4))
    if case == "checkpoint-stops-flow":
        test = policy.test_receipt_risk
        if test is None:
            raise ValueError("需要 LAB-511")
        thresholds = []
        for n in (2, 5):
            plan = tuple(range(n))
            for k in range(n + 1):
                sample = ((i, 10 if i < k else 9) for i in plan)
                if test(9, risk, alpha, plan, sample)[2]:
                    thresholds.append((n, k))
                    break
        if tuple(thresholds) != looks:
            raise ValueError("检查每个固定样本量下首次拒绝假设的超限次数")
        looks = tuple(thresholds)
    result = audit(risk, alpha, looks)
    if result != ((Fraction(1, 4), Fraction(1, 16)), Fraction(5, 16), False):
        raise ValueError("第二次检查只统计先前未告警的路径，保留无条件概率")
    return ("两次首次告警的概率分别为 1/4 和 1/16，整体误报概率 5/16 超出预算 1/4。",)


def receipt_calibrate_scene(policy, case):
    if case == "checkpoint-calibrate-demo":
        return ("每次超限概率为 1/2。第 2、3、5 次检查的累计预算为 1/8、1/4、1/4。"
                "第 2 次即使两次都超限也有 1/4 的概率，能在此时告警吗？",)
    calibrate = policy.calibrate_receipt_stops
    if calibrate is None:
        raise ValueError("需要 LAB-513")
    risk = Fraction(1, 2)
    schedule = ((2, Fraction(1, 8)), (3, Fraction(1, 4)), (5, Fraction(1, 4)))
    plan = calibrate(risk, schedule)
    expected = ((2, 3, Fraction(0)), (3, 3, Fraction(1, 8)), (5, 4, Fraction(7, 32)))
    if plan != expected:
        raise ValueError("逐点选择最小门槛，按实际累计误报概率核算余量")
    if case == "checkpoint-calibrate-flow":
        audit = policy.audit_receipt_stops
        if audit is None:
            raise ValueError("需要 LAB-512")
        looks = tuple((n, k) for n, k, _ in plan)
        for i, (_, budget) in enumerate(schedule, 1):
            _, total, within = audit(risk, budget, looks[:i])
            if total != plan[i - 1][2] or not within:
                raise ValueError("检查各前缀计划的累计误报概率")
            n, k = looks[i - 1]
            lower = looks[:i - 1] + ((n, k - 1),)
            if audit(risk, budget, lower)[2]:
                raise ValueError("门槛降低一档后应超出本次累计预算")
    return ("第 2 次不告警，第 3 次用掉 1/8。第 5 次新增 3/32，累计 7/32，仍低于 1/4。",)


def receipt_shift_scene(policy, case):
    if case == "checkpoint-shift-demo":
        return ("风险从第 4 次回放开始升高。第 3 次告警、第 5 次告警、全程未告警，"
                "哪些路径计入检出延迟？哪些路径计入回放成本？",)
    evaluate = policy.evaluate_receipt_shift
    if evaluate is None:
        raise ValueError("需要 LAB-514")
    f = Fraction
    before, after = f(1, 2), f(3, 4)
    looks = ((2, 3), (3, 3), (5, 4))
    if case == "checkpoint-shift-flow":
        calibrate = policy.calibrate_receipt_stops
        if calibrate is None:
            raise ValueError("需要 LAB-513")
        plan = calibrate(before, ((2, f(1, 8)), (3, f(1, 4)), (5, f(1, 4))))
        selected = tuple((n, k) for n, k, _ in plan)
        if selected != looks:
            raise ValueError("检查风险变化前校准的门槛")
        looks = selected
    early = evaluate(before, after, 3, looks)
    if early != (f(0), f(111, 256), f(145, 256), f(79, 37), f(37, 8)):
        raise ValueError("变化当次告警也算检出，延迟从 1 开始")
    late = evaluate(before, after, 4, looks)
    if late != (f(1, 8), f(27, 128), f(85, 128), f(2), f(19, 4)):
        raise ValueError("提前误报不计入检出延迟，但要计入回放成本")
    return ("风险从第 4 次起升高时，提前误报概率为 1/8，检出概率为 27/128。"
            "检出时平均延迟 2 次，全部路径平均回放 19/4 次。",)


def receipt_mixture_scene(policy, case):
    if case == "checkpoint-mixture-demo":
        return ("两种风险变化时点各占一半。第 3 次变化时检出概率为 111/256，"
                "第 4 次变化时为 27/128。只看成功检出，哪个场景占比更高？",)
    mix = policy.mix_receipt_shifts
    if mix is None:
        raise ValueError("需要 LAB-515")
    f = Fraction
    early = (f(0), f(111, 256), f(145, 256), f(79, 37), f(37, 8))
    late = (f(1, 8), f(27, 128), f(85, 128), f(2), f(19, 4))
    if case == "checkpoint-mixture-flow":
        evaluate = policy.evaluate_receipt_shift
        if evaluate is None:
            raise ValueError("需要 LAB-514")
        looks = ((2, 3), (3, 3), (5, 4))
        early = evaluate(f(1, 2), f(3, 4), 3, looks)
        late = evaluate(f(1, 2), f(3, 4), 4, looks)
    metrics, shares = mix(iter((("第3次", 1, early), ("第4次", 1, late))))
    if shares != (("第3次", f(37, 55)), ("第4次", f(18, 55))):
        raise ValueError("检查成功检出样本中的场景占比")
    if metrics != (f(1, 16), f(165, 512), f(315, 512), f(23, 11), f(75, 16)):
        raise ValueError("检出延迟与全部回放成本使用不同分母")
    return ("两种场景原本各占一半，成功检出中第 3 次变化占 37/55。"
            "检出时平均延迟 23/11 次，全部路径平均回放 75/16 次。",)


def receipt_decompose_scene(policy, case):
    if case == "checkpoint-decompose-demo":
        return ("快场景检出延迟从 2 降至 1，慢场景从 5 降至 3。两类实验权重从 4 比 1"
                " 变为 1 比 4。仅凭总体平均延迟变大，能判断两类场景都变慢了吗？",)
    run_receipt_decomposition(policy, case == "checkpoint-decompose-flow")
    return ("总体检出延迟增加 4/9 次。场景内指标贡献为 −17/18 次，权重变化贡献为 +25/18 次。",)


def run_receipt_decomposition(policy, integrated):
    decompose = policy.decompose_receipt_delay
    if decompose is None:
        raise ValueError("需要 LAB-516")
    f = Fraction
    old = (("快", 4, (f(0), f(1), f(0), f(2), f(2))),
           ("慢", 1, (f(0), f(1, 2), f(1, 2), f(5), f(5))))
    new = (("慢", 4, (f(0), f(1), f(0), f(3), f(3))),
           ("快", 1, (f(0), f(1, 2), f(1, 2), f(1), f(3))))
    expected = (old, (("快", 4, new[1][2]), ("慢", 1, new[0][2])),
                (("快", 1, old[0][2]), ("慢", 4, old[1][2])), tuple(reversed(new)))
    calls = []

    def mix(rows):
        index = len(calls)
        if index >= 4 or rows != expected[index]:
            raise ValueError("检查场景名对齐和四组权重、指标的组合顺序")
        calls.append(rows)
        if integrated:
            if policy.mix_receipt_shifts is None:
                raise ValueError("需要 LAB-515")
            return policy.mix_receipt_shifts(iter(rows))
        delay = (f(7, 3), f(5, 3), f(4), f(25, 9))[index]
        return (None, None, None, delay, None), ()

    result = decompose(old, new, mix)
    if len(calls) != 4 or result != (f(4, 9), f(-17, 18), f(25, 18)):
        raise ValueError("两条切换路径取平均后，两项贡献应还原总变化")
    return result


def receipt_round_scene(policy, case):
    if case == "checkpoint-round-demo":
        return ("总变化 4/9 次，两项贡献为 −17/18 和 25/18 次。分别保留两位小数后，"
                "总数显示 0.44，贡献却相加得 0.45。调整哪一项的误差更小？",)
    render = policy.round_receipt_effects
    if render is None:
        raise ValueError("需要 LAB-517")
    if case == "checkpoint-round-tie":
        thirds = (Fraction(1),) + (Fraction(1, 3),) * 3
        if render(thirds, 2) != ("1.00", "0.34", "0.33", "0.33"):
            raise ValueError("同等误差时应按输入顺序分配尾差")
        return ("三项显示为 0.34、0.33、0.33，合计 1.00。",)
    values = run_receipt_decomposition(policy, False)
    result = render(values, 2)
    if result != ("0.44", "-0.95", "1.39"):
        raise ValueError("核对负贡献的向下取整与总绝对误差")
    total, metric, weight = result
    return (f"总体检出延迟变化 {total} 次，指标贡献 {metric} 次，权重贡献 {weight} 次。",)


def receipt_precision_scene(policy, case):
    if case == "checkpoint-precision-demo":
        return ("总变化 4/9 次，告警条件为严格大于 0.44 次。若报告显示 0.44，"
                "读者和使用精确值的运行时会得出相同结论吗？",)
    select = policy.select_receipt_precision
    if select is None:
        raise ValueError("需要 LAB-518")
    values = (Fraction(4, 9), Fraction(-17, 18), Fraction(25, 18))
    rules = ((0, ">", Fraction("0.44")), (1, "<", Fraction("-0.94")))
    samples = (("0", "-1", "1"), ("0.4", "-1.0", "1.4"),
               ("0.44", "-0.95", "1.39"), ("0.444", "-0.945", "1.389"))
    calls = []
    flow = case == "checkpoint-precision-flow"
    if flow and policy.round_receipt_effects is None:
        raise ValueError("需要 LAB-517")

    def render(data, digits):
        if data != values or digits != len(calls) or digits >= len(samples):
            raise ValueError("请用原始分数逐档渲染，满足条件后立即停止")
        calls.append(digits)
        return policy.round_receipt_effects(data, digits) if flow else samples[digits]

    result = select(values, rules, 6 if flow else 2, render)
    if not flow:
        if result is not None or calls != [0, 1, 2]:
            raise ValueError("两位小数仍会改变严格大于的判断")
        return ("两位小数不足以保持阈值判断，暂不展示舍入结果。",)
    if result != (3, samples[3]) or calls != [0, 1, 2, 3]:
        raise ValueError("应选择首个同时保持两条判断的精度")
    return ("保留三位小数，−0.945 加 1.389 得 0.444，两条阈值判断均与原值一致。",)


def receipt_explain_scene(policy, case):
    if case == "checkpoint-explain-demo":
        return ("精确值 0.451 同时大于 0.45 且小于 0.48。显示为 0、0.5 或 0.45 时，"
                "哪条判断改变了？只引用一条能解释全部失败吗？",)
    explain = policy.explain_receipt_precision
    if explain is None:
        raise ValueError("需要 LAB-519")
    if case == "checkpoint-explain-greedy":
        rows = ((1, frozenset({0, 1, 2, 3})), (8, frozenset({0, 1, 4})),
                (3, frozenset({2, 3, 5})))
        if explain(5, iter(rows)) != (3, 8):
            raise ValueError("优先选择覆盖四档的规则 1 会额外引用一条规则")
        return ("规则 3 和 8 足以排除全部六档，规则 1 可以省略。",)
    select = policy.select_receipt_precision
    if select is None:
        raise ValueError("需要 LAB-518")
    values = (Fraction("0.451"),) * 2
    rules = ((0, ">", Fraction("0.45")), (0, "<", Fraction("0.48")))
    samples = ("0", "0.5", "0.45", "0.451")
    failed = (set(), set())

    def render(data, digits):
        shown = Fraction(samples[digits])
        if shown <= rules[0][2]:
            failed[0].add(digits)
        if shown >= rules[1][2]:
            failed[1].add(digits)
        return (samples[digits],) * 2

    for limit, display, evidence in ((2, None, (1, 2)), (3, (3, ("0.451", "0.451")), None)):
        failed[0].clear()
        failed[1].clear()
        if select(values, rules, limit, render) != display:
            raise ValueError("仅三位小数能同时保持两条判断")
        rows = ((i, frozenset(digits)) for i, digits in enumerate(failed, 1))
        if explain(limit, rows) != evidence:
            raise ValueError("两位时需共同引用两条规则，三位时应撤回失败解释")
    return ("规则 1 排除零位和两位，规则 2 排除一位。允许三位后两条判断都保留。",)


def receipt_proof_scene(policy, case):
    if case == "checkpoint-proof-demo":
        return ("零位时规则 3 的记录丢失，规则 8 确认失真。一位时两条规则都未失真。"
                "哪一档能推翻这份解释？",)
    verify = policy.verify_receipt_explanation
    if verify is None:
        raise ValueError("需要 LAB-520")
    if case == "checkpoint-proof-gap":
        records = ((None, False), (False, False))
        if verify(1, (3, 8), lambda r, d: records[d][(3, 8).index(r)]) != ("gap", 1):
            raise ValueError("零位证据不全，一位却已确定存在缺口")
        return ("一位时两条引用均未失真，不能据此排除一位。",)
    explain = policy.explain_receipt_precision
    if explain is None:
        raise ValueError("需要 LAB-519")
    failures = {3: frozenset({0, 1}), 8: frozenset({1, 2}), 9: frozenset({2})}
    ids = explain(2, iter(failures.items()))
    if ids != (3, 8):
        raise ValueError("请核对 LAB-519 的同长解释排序")
    records = {(r, d): d in failed for r, failed in failures.items() for d in range(3)}
    for missing, expected in (((3, 1), ("verified", None)), ((8, 2), ("unknown", 2))):
        del records[missing]
        if verify(2, ids, lambda r, d: records.get((r, d))) != expected:
            raise ValueError("只能使用已引用的证据，不能让规则 9 替代缺失的规则 8")
    return ("一位仍有规则 8 作证。两位的规则 8 记录丢失后，原解释暂时无法核实。",)


def receipt_stamp_scene(policy, case):
    if case == "checkpoint-stamp-demo":
        return ("版本 2 只排除零位，版本 4 只排除一位。先查旧版零位，再查新版一位，"
                "会得到什么结论？哪一版真正支持它？",)
    stable = policy.read_stable_receipt
    if stable is None:
        raise ValueError("需要 LAB-521")
    if case == "checkpoint-stamp-busy":
        def busy():
            raise ValueError("写入期间不能核验")

        reads = []

        def stamp():
            reads.append(3)
            if len(reads) > 2:
                raise ValueError("读取次数超过两轮预算")
            return 3

        if stable(2, stamp, busy) is not None or len(reads) != 2:
            raise ValueError("两轮都在写入，不能发布结论")
        return ("两轮预算用尽，尚未取得稳定版本。",)
    verify = policy.verify_receipt_explanation
    if verify is None:
        raise ValueError("需要 LAB-520")
    version = 2
    evidence = {2: (True, False), 4: (False, True)}
    history = []

    def probe(rule, digits):
        nonlocal version
        result = evidence[version][digits]
        version = 4
        return result

    def review():
        verdict = verify(1, (8,), probe)
        history.append(verdict)
        return verdict

    result = stable(2, lambda: version, review)
    if history != [("verified", None), ("gap", 0)] or result != (4, ("gap", 0)):
        raise ValueError("跨版本拼出的通过结论必须丢弃，再从零位开始复核")
    return ("首轮混用了版本 2 和 4。重新核验版本 4 后发现零位缺少支持。",)


def receipt_join_scene(policy, case):
    if case == "checkpoint-join-demo":
        return ("同一版本先收到通过，再收到零位缺口，最后重投一次通过。"
                "如果把最后两条先合并，报告结论应该改变吗？",)
    join = policy.join_receipt_reviews
    if join is None:
        raise ValueError("需要 LAB-522")
    if case == "checkpoint-join-replay":
        ok, gap = (4, ("verified", None)), (4, ("gap", 0))
        conflict = (4, ("conflict", None))
        if join(join(ok, gap), ok) != conflict or join(ok, join(gap, ok)) != conflict:
            raise ValueError("不同分组都必须保留版本 4 的冲突")
        return ("两种分组都保留冲突，重投通过记录不能当作多数票。",)
    stable = policy.read_stable_receipt
    if stable is None:
        raise ValueError("需要 LAB-521")
    old = stable(1, lambda: 2, lambda: ("verified", None))
    busy = stable(1, lambda: 3, lambda: ("gap", 0))
    latest = stable(1, lambda: 4, lambda: ("unknown", 1))
    if (old, busy, latest) != ((2, ("verified", None)), None, (4, ("unknown", 1))):
        raise ValueError("请核对 LAB-521 的稳定版本与预算耗尽结果")
    if join(join(latest, busy), old) != latest or join(old, join(busy, latest)) != latest:
        raise ValueError("旧版通过与读取失败都不能覆盖新版证据不足的结论")
    return ("版本 4 的一位证据不足。版本 2 的通过结果迟到，报告仍需保留疑问。",)


def receipt_origin_scene(policy, case):
    if case == "checkpoint-origin-demo":
        return ("记录 1 和 2 都报告零位缺口，记录 5 报告一位缺口。"
                "若只保存编号最小的两条，审查人能复现冲突吗？",)
    trace = policy.trace_receipt_conflict
    if trace is None:
        raise ValueError("需要 LAB-523")
    a, b = (4, 1, ("gap", 0)), (4, 2, ("gap", 0))
    c, d = (4, 5, ("gap", 1)), (4, 9, ("verified", None))
    if case == "checkpoint-origin-split":
        left, right = trace(iter((d, a))), trace(iter((c, b)))
        if left != (a, d) or right != (b, c):
            raise ValueError("每个分片都应保留两条不同结论的原始记录")
        if trace(iter(right + left + right)) != (a, c):
            raise ValueError("合并后最小冲突对跨越两个分片")
        return ("记录 1 和 5 来自不同分片，重投分片也能复现同一冲突。",)
    join = policy.join_receipt_reviews
    if join is None:
        raise ValueError("需要 LAB-522")
    fresh = (6, 12, ("unknown", 1))
    for rows, expected, verdict in (
        ((b, d, c, a), (a, c), (4, ("conflict", None))),
        ((b, d, fresh, c, a), (fresh,), (6, fresh[2])),
    ):
        evidence = trace(iter(rows))
        if evidence != expected:
            raise ValueError("请核对最高版本及保留的记录编号")
        summary = None
        for version, _, result in evidence:
            summary = join(summary, (version, result))
        if summary != verdict:
            raise ValueError("保留的证据必须能重建复核摘要")
    return ("记录 1 和 5 重现版本 4 的冲突。版本 6 到达后，仅记录 12 支持当前摘要。",)


def receipt_omit_scene(policy, case):
    if case == "checkpoint-omit-demo":
        return ("两份轨迹分别为「查、读、读、判」和「查、读、判」。"
                "仅凭事件名，能认定漏记的是第二次读吗？",)
    locate = policy.locate_receipt_omission
    if locate is None:
        raise ValueError("需要 LAB-524")
    if case == "checkpoint-omit-repeat":
        short = ("查", "读", "判")
        if locate(short, ("查", "读", "读", "判")) != ("left", 1, 2):
            raise ValueError("两个读事件都能解释差异，不能只报首个不匹配位置")
        if locate(short, ("查", "读", "存", "发")) is not None:
            raise ValueError("长度相差一步仍需核对其余事件")
        return ("左侧可能漏记下标 1 或 2 的读事件。第二组无法用一次漏记解释。",)
    trace = policy.trace_receipt_conflict
    if trace is None:
        raise ValueError("需要 LAB-523")
    a, b, c = (4, 1, ("gap", 0)), (4, 2, ("gap", 0)), (4, 5, ("verified", None))
    pair = trace(iter((b, c, a)))
    if pair != (a, c):
        raise ValueError("请先选出编号最小的冲突对")
    logs = {1: ("查", "读", "校验", "判"), 2: ("查", "读", "读", "判"), 5: ("查", "读", "判")}
    left, right = pair
    if locate(logs[left[1]], logs[right[1]]) != ("right", 2, 2):
        raise ValueError("请按记录编号查轨迹，并用长轨迹下标定位")
    return ("记录 5 比记录 1 少一条校验日志。是否实际跳过校验仍需另查。",)


def receipt_tally_scene(policy, case):
    if case == "checkpoint-tally-demo":
        return ("计划为查、读、读、判，日志为查、读、判。独立计数显示前两步都执行了。"
                "能排除哪一次跳读？还能排除仅漏记吗？",)
    audit = policy.audit_receipt_steps
    if audit is None:
        raise ValueError("需要 LAB-525")
    if case == "checkpoint-tally-clash":
        if audit((1, 2), iter(((4, 4), (2, 1)))) != (False, None):
            raise ValueError("前两步少执行一步，前四步却全部执行，两种解释都不成立")
        return ("累计计数互相矛盾，应检查计数来源和单次缺失假设。",)
    locate = policy.locate_receipt_omission
    if locate is None:
        raise ValueError("需要 LAB-524")
    result = locate(("查", "读", "读", "判"), ("查", "读", "判"))
    if result != ("right", 1, 2):
        raise ValueError("先保留两次读取的候选位置")
    samples = ((2, 2), (3, 2))
    if audit(result[1:], iter(samples[:1])) != (True, (2, 2)):
        raise ValueError("前两步执行完毕仍不能排除仅漏记")
    if audit(result[1:], iter(samples)) != (False, (2, 2)):
        raise ValueError("第三步计数未增加，需检查第二次读取")
    return ("前两步计数只排除了跳过第一次读取。加入第三步计数后，模型仅支持跳过第二次读取。",)


def receipt_batchcut_scene(policy, case):
    if case == "checkpoint-batchcut-demo":
        return ("可能跳过下标 2 或 3，也可能仅漏记。查前 4 步的计数，"
                "哪些解释会给出同一个读数？若想完全区分，还需查哪里？",)
    plan = policy.plan_receipt_samples
    if plan is None:
        raise ValueError("需要 LAB-526")
    if case == "checkpoint-batchcut-sparse":
        state = (False, (0, 9))
        if plan(state, (1, 3, 5, 7, 9), 4) != (3, 7):
            raise ValueError("只允许查询已有的前缀计数，且每组最多四种解释")
        if plan(state, (1, 3, 8, 9), 4) is not None:
            raise ValueError("下标 3 到 7 无法再细分")
        return ("查前 3 和前 7 步即可。若中间缺少采样点，五种解释将无法区分。",)
    audit = policy.audit_receipt_steps
    if audit is None:
        raise ValueError("需要 LAB-525")
    span = (0, 6)
    prior = ((2, 2),)
    state = audit(span, iter(prior))
    if state != (True, (2, 6)):
        raise ValueError("前两步全部执行，仍有六种解释")
    sites = plan(state, (3, 4, 5, 6, 7), 2)
    if sites != (4, 6):
        raise ValueError("两次查询应把六种解释分成三组")
    archive = {4: 4, 6: 5}
    samples = prior + tuple((k, archive[k]) for k in sites)
    if audit(span, iter(samples)) != (False, (4, 5)):
        raise ValueError("请用补查计数重新核验跳步范围")
    return ("并行查前 4 和前 6 步，读数为 4 和 5。仍可能跳过下标 4 或 5。",)


def receipt_dropcut_scene(policy, case):
    if case == "checkpoint-dropcut-demo":
        return ("六种解释被两次查询分成三组，每组两种。若两个读数都来自同一节点，"
                "该节点离线后还能排除几种解释？分开存放会怎样？",)
    bound = policy.bound_receipt_outages
    if bound is None:
        raise ValueError("需要 LAB-527")
    if case == "checkpoint-dropcut-tail":
        state = (True, (2, 3))
        if bound(state, ((4, "a"), (8, "b")), 1) != 2:
            raise ValueError("任一节点在线都能区分仅漏记和实际跳步")
        if bound(state, ((4, "a"), (8, "a")), 1) != 3:
            raise ValueError("同一节点上的两个读数会一起丢失")
        return ("两次查询区分的解释相同，分开存放后仍能承受单节点离线。",)
    plan = policy.plan_receipt_samples
    if plan is None:
        raise ValueError("需要 LAB-526")
    state = (True, (2, 6))
    sites = plan(state, (3, 4, 5, 6, 7), 2)
    if sites != (4, 6):
        raise ValueError("请先核对无故障时的查询计划")
    shared = tuple((k, "a") for k in sites)
    split = tuple(zip(sites, ("a", "b")))
    if (bound(state, shared, 0), bound(state, shared, 1), bound(state, split, 1)) != (2, 6, 4):
        raise ValueError("请按离线节点数核算同时丢失的查询")
    return ("正常时最多剩两种解释。单节点离线时，集中存放最多剩六种，分开存放最多剩四种。",)


def receipt_outage_scene(policy, case):
    if case == "checkpoint-outage-demo":
        return ("节点 b 离线，节点 a 应返回前 2 和前 9 步的计数。收到了两份前 2 步的"
                "读数，能凭响应条数认定记录完整吗？",)
    replay = policy.replay_receipt_outage
    if replay is None:
        raise ValueError("需要 LAB-528")
    state = (False, (0, 9))
    queries = ((2, "a"), (4, "b"), (7, "b"), (9, "a"))
    lost = frozenset({"b"})
    if case == "checkpoint-outage-duplicate":
        if replay(state, queries, 1, lost, iter(((2, 2), (2, 2))), 8) is not False:
            raise ValueError("重复响应不能替代缺失的前 9 步计数")
        return ("响应数量正确，但缺少前 9 步计数，拒绝采信。",)
    bound = policy.bound_receipt_outages
    if bound is None:
        raise ValueError("需要 LAB-527")
    worst = bound(state, queries, 1)
    if worst != 7:
        raise ValueError("先核对单节点离线时的最大解释数")
    if replay(state, queries, 1, lost, iter(((9, 8), (2, 2))), worst) is not True:
        raise ValueError("跳过下标 2 至 8 都符合这份记录")
    if replay(state, queries, 1, lost, iter(((9, 8), (2, 1))), worst) is not False:
        raise ValueError("同一故障下的另一组读数只能支持两种解释")
    return ("节点 b 离线时，第一组读数达到七种解释的上界，第二组仅支持两种。",)


def receipt_suspect_scene(policy, case):
    if case == "checkpoint-suspect-demo":
        return ("节点 a 说前两步只执行了一步，节点 b 说前四步全部执行。"
                "分别忽略其中一方都能解释剩余读数，能直接认定谁出错吗？",)
    find = policy.find_receipt_suspects
    if find is None:
        raise ValueError("需要 LAB-529")
    state = (False, (0, 9))
    rows = ((2, "a", 1), (4, "b", 4), (7, "c", 6))
    if case == "checkpoint-suspect-group":
        if find(state, iter(rows + ((9, "a", 9),))) != (("a", 3),):
            raise ValueError("排除节点 a 时应同时移除它的两条读数")
        if find(state, iter(rows + ((9, "d", 9),))) != ():
            raise ValueError("最后一条来自独立节点，排除任一节点都不能恢复一致")
        return ("两条异常读数同属 a 时可优先复查 a。若来自不同节点，单节点假设不足。",)
    replay = policy.replay_receipt_outage
    if replay is None:
        raise ValueError("需要 LAB-528")
    candidates = find(state, iter(rows))
    if candidates != (("a", 3), ("b", 2)):
        raise ValueError("应保留两种单节点排除假设")
    queries = tuple((k, node) for k, node, _ in rows)
    for suspect, count in candidates:
        readings = ((k, value) for k, node, value in rows if node != suspect)
        if replay(state, queries, 1, frozenset({suspect}), readings, count) is not True:
            raise ValueError("排除候选节点后的读数与解释数不符")
    return ("模拟排除 a 后有三种解释，排除 b 后有两种。两份记录都通过复核，仍需独立证据。",)


def receipt_dispute_scene(policy, case):
    if case == "checkpoint-dispute-demo":
        return ("排除 a 后可能跳过下标 4 至 6，排除 b 后可能跳过 0 或 1。"
                "查前一步和查前三步，哪一种保证区分两个假设？",)
    choose = policy.choose_receipt_referee
    if choose is None:
        raise ValueError("需要 LAB-530")
    state = (False, (0, 9))
    rows = ((2, "a", 1), (4, "b", 4), (7, "c", 6))
    offers = ((2, 0, frozenset({"mirror", "c"})), (5, 1, frozenset({"d"})))
    if case == "checkpoint-dispute-source":
        if choose(state, rows, ("a", "b"), iter(offers)) is not None:
            raise ValueError("镜像依赖原节点 c，独立的前五步计数又可能相同")
        return ("现有报价无法保证区分，保留两个假设。",)
    find = policy.find_receipt_suspects
    if find is None:
        raise ValueError("需要 LAB-529")
    candidates = find(state, iter(rows))
    if candidates != (("a", 3), ("b", 2)):
        raise ValueError("先核对两组候选及各自的解释数")
    pair = tuple(node for node, _ in candidates)
    offers += ((3, 2, frozenset({"d"})), (4, 3, frozenset({"e"})))
    if choose(state, rows, pair, iter(offers)) != (3, "b", "a"):
        raise ValueError("检查费用、来源，以及读数对应的是被排除的节点")
    return ("选择独立的前三步计数。读到 2 时复查 b，读到 3 时复查 a。",)


def receipt_lineage_scene(policy, case):
    if case == "checkpoint-lineage-demo":
        return ("镜像 a 和 b 都读取原始来源 s。若 s 又改为读取 a，"
                "前后两张图都重复遇到节点，哪张图无法追溯到原始来源？",)
    check = policy.check_receipt_lineage
    if check is None:
        raise ValueError("需要 LAB-531")
    if case == "checkpoint-lineage-cycle":
        graph = {"r": ("a", "b"), "a": ("s",), "b": ("s",), "s": ()}
        allowed = frozenset(graph)
        if check("r", allowed, graph.get) != allowed:
            raise ValueError("两条路径汇合到 s，不能误判为环")
        graph["s"] = ("a",)
        if check("r", allowed, graph.get) is not None:
            raise ValueError("a 和 s 循环引用，不能采信")
        return ("共享上游可以追溯，循环引用无法通过核验。",)
    choose = policy.choose_receipt_referee
    if choose is None:
        raise ValueError("需要 LAB-530")
    rows = ((2, "a", 1), (4, "b", 4), (7, "c", 6))
    allowed = frozenset({"mirror", "d"})
    plan = choose((False, (0, 9)), rows, ("a", "b"), iter(((3, 2, allowed),)))
    if plan != (3, "b", "a"):
        raise ValueError("请核对独立取证计划")
    original = {"mirror": ("d",), "d": ()}
    rerouted = {"mirror": ("d",), "d": ("c",)}
    if check("mirror", allowed, original.get) != allowed:
        raise ValueError("原始路径应通过核验")
    if check("mirror", allowed, rerouted.__getitem__) is not None:
        raise ValueError("实际路径回到原节点 c，必须撤回对该读数的采信")
    return ("前三步读到 2 时，原路径支持复查 b。改走 c 后即使读数相同，也要保留两个假设。",)


def receipt_cluster_scene(policy, case):
    if case == "checkpoint-cluster-demo":
        return ("甲、乙分别读取 a 和 b，都支持同一假设。丙同时读取 a 和 b，也表示支持。"
                "按共享来源分组，丙到达前后各有几票？",)
    track = policy.track_receipt_groups
    if track is None:
        raise ValueError("需要 LAB-532")
    if case == "checkpoint-cluster-bridge":
        rows = ((True, frozenset({"a"})), (True, frozenset({"b"})),
                (True, frozenset({"a", "b"})), (False, frozenset({"b"})))
        if list(track(iter(rows))) != [(1, 0, 0), (2, 0, 0), (1, 0, 0), (0, 0, 1)]:
            raise ValueError("先合并两个支持组，再把整个关联组转为冲突")
        return ("第三条响应把两票合为一票。第四条意见相反，整组停止计票。",)
    check = policy.check_receipt_lineage
    if check is None:
        raise ValueError("需要 LAB-531")
    graph = {"a": (), "b": (), "left": ("a",), "right": ("b",),
             "bad": ("a", "b", "bad"), "both": ("a", "b")}
    allowed = frozenset(graph)
    inputs = ((True, "left"), (False, "right"), (True, "bad"), (True, "both"))
    rows = ((vote, check(root, allowed, graph.get)) for vote, root in inputs)
    if list(track(rows)) != [(1, 0, 0), (1, 1, 0), (1, 1, 0), (0, 0, 1)]:
        raise ValueError("循环引用不能合并两组，只有核验通过的共同来源才能建立关联")
    return ("循环引用未参与计票。最后一份响应确认共享上游，两组意见合为一个冲突组。",)


def receipt_unlink_scene(policy, case):
    if case == "checkpoint-unlink-demo":
        return ("甲支持、乙反对，丙同时引用两人的来源，把它们连成冲突组。"
                "撤回丙后还剩几个组？再次撤回丙会改变票数吗？",)
    replay = policy.replay_receipt_withdrawals
    if replay is None:
        raise ValueError("需要 LAB-533")
    a, b = (True, frozenset({"a"})), (False, frozenset({"b"}))
    bridge = (True, frozenset({"a", "b"}))
    clash, split, no = (0, 0, 1), (1, 1, 0), (0, 1, 0)
    if case == "checkpoint-unlink-repeat":
        calls = []

        def track(stream):
            calls.append(tuple(stream))
            return iter((no, split, clash))

        history = replay((a, b, bridge), (2, 0, 2), track)
        if calls != [(b, a, bridge)] or history != (clash, split, no, no):
            raise ValueError("按首次撤回时间倒序补回，重复撤回只保留统计点")
        return ("撤回连接两组的响应后恢复一票支持、一票反对。末次重复撤回不影响计票。",)
    track = policy.track_receipt_groups
    if track is None:
        raise ValueError("需要 LAB-532")
    history = replay((a, b, bridge, bridge), (2, 3, 1, 0), track)
    if history != (clash, clash, split, (1, 0, 0), (0, 0, 0)):
        raise ValueError("两条连接记录内容相同，必须全部撤回后才会拆组")
    return ("撤回第一条连接记录后仍有冲突，第二条撤回后才拆组。全部撤回后计数归零。",)


def receipt_lapse_scene(policy, case):
    if case == "checkpoint-lapse-demo":
        return ("报告起初暂停，时刻 2 达标，需持续 3 个时间单位。时刻 5 又出现冲突。"
                "两次暂停之间有没有可展示的时间？",)
    lapses = policy.receipt_lapses
    if lapses is None:
        raise ValueError("需要 LAB-534")
    if case == "checkpoint-lapse-boundary":
        ok, clash = (2, 0, 0), (2, 0, 1)
        events = ((0, clash), (2, ok), (5, clash), (6, ok), (7, clash), (7, ok))
        if lapses(iter(events), 3, 12) != ((0, 9),):
            raise ValueError("时刻 5 没有展示时长，时刻 7 的批次最终仍达标")
        return ("暂停区间为 [0, 9)，同一时刻的中间状态未重置恢复期限。",)
    track = policy.track_receipt_groups
    replay = policy.replay_receipt_withdrawals
    if track is None or replay is None:
        raise ValueError("需要 LAB-532 和 LAB-533")
    rows = ((True, frozenset({"a"})), (True, frozenset({"b"})), (False, frozenset({"a", "b"})))
    history = replay(rows, (2, 0, 1), track)
    if history != ((0, 0, 1), (2, 0, 0), (1, 0, 0), (0, 0, 0)):
        raise ValueError("撤回反对意见后应拆成两个支持组")
    if lapses(zip((0, 2, 8, 10), history, strict=True), 3, 12) != ((0, 5), (8, 12)):
        raise ValueError("时刻 2 开始等待，时刻 8 支持不足须立即暂停")
    return ("撤回冲突证据后连续达标三单位，报告仅在 [5, 8) 可展示。",)


def receipt_exposure_scene(policy, case):
    if case == "checkpoint-exposure-demo":
        return ("报告在 [2, 8) 暂停。甲打开两个页面，分别展示于 [1, 6) 和 [3, 8)。"
                "若直接相加两个页面在暂停期的展示时长，会多算多久？",)
    measure = policy.measure_receipt_exposure
    if measure is None:
        raise ValueError("需要 LAB-535")
    if case == "checkpoint-exposure-tabs":
        views = (("甲", 1, 6), ("乙", 4, 6), ("甲", 3, 8), ("丙", 6, 9))
        if measure(((2, 8),), iter(views)) != (10, 2, 4):
            raise ValueError("甲的两个页面只算一人，时刻 6 乙离开与丙进入同时生效")
        return ("累计影响 10 人时，首次在时刻 4 达到两人峰值。",)
    lapses = policy.receipt_lapses
    if lapses is None:
        raise ValueError("需要 LAB-534")
    events = ((0, (0, 0, 1)), (2, (2, 0, 0)), (8, (1, 0, 0)))
    pauses = lapses(iter(events), 3, 12)
    if pauses != ((0, 5), (8, 12)):
        raise ValueError("请先核对等待恢复期间和再次暂停后的区间")
    views = (("丙", 8, 11), ("甲", 3, 9), ("乙", 4, 8))
    if measure(pauses, iter(views)) != (7, 2, 4):
        raise ValueError("排除正常展示的 [5, 8)，两次峰值取较早的时刻")
    return ("两段暂停分别影响 3 和 4 人时。时刻 4 和 8 都达到两人峰值，首次为 4。",)


def receipt_censor_scene(policy, case):
    if case == "checkpoint-censor-demo":
        return ("同一页面的两个观察者分别把关闭时刻限定在 [3, 8] 和 [5, 9]。"
                "哪些时刻能同时满足两份记录？",)
    bound = policy.bound_receipt_exposure
    if bound is None:
        raise ValueError("需要 LAB-536")
    pauses = ((0, 10),)
    if case == "checkpoint-censor-clash":
        def forbidden(*args):
            raise AssertionError("页面约束冲突时不能调用统计器")

        rows = ((1, "甲", 0, 3, 5), (1, "甲", 0, 6, 8))
        try:
            bound(pauses, iter(rows), forbidden)
        except ValueError:
            return ("两个关闭窗口没有交集，已拒绝生成影响范围。",)
        raise ValueError("同一页面不能同时满足两份记录")
    measure = policy.measure_receipt_exposure
    if measure is None:
        raise ValueError("需要 LAB-535")
    rows = ((1, "甲", 0, 3, 8), (2, "甲", 4, 6, 6),
            (1, "甲", 0, 5, 9), (3, "乙", 6, 9, 9))
    if bound(pauses, iter(rows), measure) != ((9, 11), (1, 2)):
        raise ValueError("先收窄页面 1 的关闭窗口，再按读者合并重叠展示")
    return ("累计影响为 9 至 11 人时，人数峰值为 1 至 2 人。",)


def receipt_peakset_scene(policy, case):
    if case == "checkpoint-peakset-demo":
        return ("两对页面分别可能在时刻 2 和 6 重叠。如果只有后一对重叠，"
                "首次两人峰值会出现在何时？所有页面一起延长还能看到这个答案吗？",)
    peaks = policy.possible_receipt_peaks
    if peaks is None:
        raise ValueError("需要 LAB-537")
    if case == "checkpoint-peakset-gap":
        calls = []

        def measure(pauses, views):
            ((_, _, end),) = views
            calls.append(end)
            return (0, 0, None) if end <= 5 else (min(end, 8) - 5, 1, 5)

        times = peaks(((5, 8),), (("甲", 0, 1, 10**15),), measure)
        if times != frozenset({None, 5}) or sorted(calls) != [1, 6]:
            raise ValueError("关闭时刻 5 不含时刻 5，最早覆盖暂停起点的是 6")
        return ("只需两次统计，可能没有影响，也可能在时刻 5 首次达到峰值。",)
    bound = policy.bound_receipt_exposure
    measure = policy.measure_receipt_exposure
    if bound is None or measure is None:
        raise ValueError("需要 LAB-535 和 LAB-536")
    pauses = ((0, 8),)
    pages = (("甲", 0, 1, 3), ("乙", 2, 3, 3), ("丙", 4, 5, 7), ("丁", 6, 7, 7))
    rows = ((i, *page) for i, page in enumerate(pages))
    if bound(pauses, rows, measure) != ((4, 8), (1, 2)):
        raise ValueError("请先核对累计人时和峰值人数范围")
    if peaks(pauses, pages, measure) != frozenset({0, 2, 6}):
        raise ValueError("只延长丙的展示时，首次峰值会移到时刻 6")
    return ("峰值为一至两人。只看最早和最晚关闭会漏掉首次峰值时刻 6。",)


def receipt_peakmass_scene(policy, case):
    if case == "checkpoint-peakmass-demo":
        return ("关闭时刻在 1、2、3 中等概率取值，1 和 2 共用代表 1，3 单独一类。"
                "两个代表各占一半吗？",)
    weight = policy.weight_receipt_peaks
    if weight is None:
        raise ValueError("需要 LAB-538")
    if case == "checkpoint-peakmass-hole":
        rows = (((1, 5), 0), ((3, 5), 2), ((1, 7), 6), ((1, 5), 0))
        try:
            weight(((1, 3), (5, 7)), iter(rows))
        except ValueError:
            return ("四条记录中有一条重复，缺少组合 (3, 7)，拒绝发布概率。",)
        raise ValueError("样本总数正确也可能同时有重复和缺失")
    peaks = policy.possible_receipt_peaks
    measure = policy.measure_receipt_exposure
    if peaks is None or measure is None:
        raise ValueError("需要 LAB-535 和 LAB-537")
    pages = (("甲", 0, 1, 3), ("乙", 2, 3, 3), ("丙", 4, 5, 7), ("丁", 6, 7, 7))
    samples = []

    def observe(pauses, views):
        rows = tuple(views)
        result = measure(pauses, iter(rows))
        samples.append((tuple(row[2] for row in rows), result[2]))
        return result

    if peaks(((0, 8),), pages, observe) != frozenset({0, 2, 6}) or len(samples) != 4:
        raise ValueError("请核对四种代表组合和三种首次峰值时刻")
    windows = tuple(page[2:] for page in pages)
    if weight(windows, iter(samples)) != {0: Fraction(4, 9), 2: Fraction(1, 3), 6: Fraction(2, 9)}:
        raise ValueError("应按原始整数取值数加权，再合并相同峰值时刻")
    return ("在独立均匀假设下，首次峰值出现在时刻 6 的概率为 2/9，四种组合的权重不同。",)


def receipt_peakgrid_scene(policy, case):
    if case == "checkpoint-peakgrid-demo":
        return ("第一页计划代表为 1 和 3，第二页为 5 和 7。只收到 (1, 5) 与 (1, 7)。"
                "如果从已收样本反推计划，会遗漏什么？",)
    gap = policy.find_receipt_gap
    if gap is None:
        raise ValueError("需要 LAB-539")
    if case == "checkpoint-peakgrid-axis":
        if gap(((1, 3), (5, 7)), iter(((1, 7), (1, 5)))) != (3, 5):
            raise ValueError("代表 3 整类缺失，应先补字典序最小的组合")
        return ("计划里有四组，代表 3 对应的两组全部缺失。先补 (3, 5)。",)
    weight = policy.weight_receipt_peaks
    if weight is None:
        raise ValueError("需要 LAB-538")
    axes = ((1, 3), (3,), (5, 7), (7,))
    samples = {(1, 3, 5, 7): 0, (1, 3, 7, 7): 6}
    archive = {(3, 3, 5, 7): 2, (3, 3, 7, 7): 2}
    for expected in archive:
        missing = gap(axes, iter(samples))
        if missing != expected:
            raise ValueError("按独立计划逐次定位下一条缺失组合")
        samples[missing] = archive[missing]
    if gap(axes, iter(samples)) is not None:
        raise ValueError("补齐后应确认没有缺失组合")
    windows = ((1, 3), (3, 3), (5, 7), (7, 7))
    if weight(windows, iter(samples.items())) != {0: Fraction(4, 9), 2: Fraction(1, 3), 6: Fraction(2, 9)}:
        raise ValueError("请对补齐后的四条样本重新加权")
    return ("补回两条记录后，首次峰值在时刻 2 的概率为 1/3。漏报不能当作概率为零。",)


def receipt_peakrange_scene(policy, case):
    if case == "checkpoint-peakrange-demo":
        return ("九份等权的原始取值中，已确认四份首次峰值在时刻 0，其余待查。"
                "时刻 2 还没有命中记录，能直接报告概率为零吗？",)
    bound = policy.bound_partial_peaks
    if bound is None:
        raise ValueError("需要 LAB-540")
    if case == "checkpoint-peakrange-none":
        axes = (((0, 3), (3, 1)),)
        rows = (((0,), None), ((3,), 2))
        p = Fraction(3, 4)
        if list(bound(axes, iter(rows), None)) != [(p, 1), (p, p)]:
            raise ValueError("无影响是已知结果，应计入命中权重")
        return ("确认无影响的概率下界为 3/4，第二条返回后上界也降到 3/4。",)
    gap = policy.find_receipt_gap
    if gap is None:
        raise ValueError("需要 LAB-539")
    axes = (((1, 2), (3, 1)), ((3, 1),), ((5, 2), (7, 1)), ((7, 1),))
    plan = tuple(tuple(t for t, _ in axis) for axis in axes)
    samples = {(1, 3, 5, 7): 0, (1, 3, 7, 7): 6}
    for expected in ((3, 3, 5, 7), (3, 3, 7, 7)):
        missing = gap(plan, iter(samples))
        if missing != expected:
            raise ValueError("请按计划顺序定位缺失样本")
        samples[missing] = 2
    p = Fraction(1, 3)
    if list(bound(axes, iter(samples.items()), 2)) != [
        (0, Fraction(5, 9)), (0, p), (Fraction(2, 9), p), (p, p)
    ]:
        raise ValueError("两次补算分别确认 2/9 和 1/9 的命中权重")
    return ("补算前时刻 2 的概率为 0 至 1/3。补回两条记录后，区间收敛到 1/3。",)


def receipt_peakrank_scene(policy, case):
    if case == "checkpoint-peakrank-demo":
        return ("剩余三组样本的权重分别为 4、2、2。只能补算两组，若最重的一组没有命中，"
                "它对缩小概率区间还有帮助吗？",)
    rank = policy.rank_missing_peaks
    if rank is None:
        raise ValueError("需要 LAB-541")
    if case == "checkpoint-peakrank-tie":
        axes = (((3, 3), (1, 2)), ((7, 2), (5, 3)))
        if rank(axes, frozenset({(3, 5)}), 2) != ((1, 5), (3, 7)):
            raise ValueError("最重组合已确认，两组权重同为 6，按实际代表时刻排序")
        return ("跳过已确认组合后，先补 (1, 5)，再补 (3, 7)。",)
    bound = policy.bound_partial_peaks
    if bound is None:
        raise ValueError("需要 LAB-540")
    axes = (((1, 2), (3, 1)), ((5, 2), (7, 1)))
    archive = {(1, 5): 0, (1, 7): 6, (3, 5): 2, (3, 7): 2}
    prior = (3, 7)
    plan = rank(axes, frozenset({prior}), 2)
    if plan != ((1, 5), (1, 7)):
        raise ValueError("两次预算应先覆盖权重 4，再按字典序选择权重 2 的组合")
    samples = ((point, archive[point]) for point in (prior, *plan))
    low = Fraction(1, 9)
    if list(bound(axes, samples, 2)) != [(low, 1), (low, Fraction(5, 9)), (low, Fraction(1, 3))]:
        raise ValueError("两条补算结果均未命中，只有概率上界下降")
    return ("两次补算都未命中时刻 2，概率区间宽度仍从 8/9 缩至 2/9。",)


def receipt_peakstop_scene(policy, case):
    if case == "checkpoint-peakstop-demo":
        return ("剩余组合权重为 4 和 3，总权重 12，之前没有命中。"
                "5/12 位于 0 和 7/12 之间，能否由这两组凑出？",)
    stop = policy.stop_peak_review
    if stop is None:
        raise ValueError("需要 LAB-542")
    if case == "checkpoint-peakstop-hole":
        def forbidden(point):
            raise ValueError("现有信息已经足够，不应继续查询")

        plan = (((6,), 4), ((10,), 3))
        if stop(12, 0, plan, Fraction(5, 12), 2, forbidden) != ("impossible", 0):
            raise ValueError("检查剩余权重能否精确凑出 5")
        return ("剩余命中权重只能为 0、3、4 或 7，无需补算即可排除 5/12。",)
    rank = policy.rank_missing_peaks
    if rank is None:
        raise ValueError("需要 LAB-541")
    axis = ((10, 3), (1, 5), (6, 4))
    order = rank((axis,), frozenset(), 3)
    if order != ((1,), (6,), (10,)):
        raise ValueError("需要按权重排列全部未确认组合")
    weights = dict(axis)
    plan = tuple((point, weights[point[0]]) for point in order)
    reads = []

    def probe(point):
        reads.append(point)
        return False

    if stop(12, 0, plan, Fraction(5, 12), 3, probe) != ("impossible", 1) or reads != [(1,)]:
        raise ValueError("首组未命中后应停止，不能继续读取后两组")
    return ("权重 5 的组合未命中，余下两组凑不出 5。提前停止，节省两次查询。",)


def receipt_peakproof_scene(policy, case):
    if case == "checkpoint-peakproof-demo":
        return ("已命中权重 5，总权重 12，剩余两组权重为 4 和 3。报告声称概率为 5/12。"
                "哪些后续结果能支持报告？只改变一组能否推翻它？",)
    witness = policy.witness_pending_peaks
    if witness is None:
        raise ValueError("需要 LAB-543")
    if case == "checkpoint-peakproof-tie":
        pair = witness(10, 2, (4, 2, 2), Fraction(3, 5))
        if pair != ((False, True, True), (False, False, False)):
            raise ValueError("两组权重 2 也能凑出 4，先比较第一位能否为 False")
        return ("支持假设优先保留第一组未命中，反驳假设可取全部未命中。",)
    stop = policy.stop_peak_review
    if stop is None:
        raise ValueError("需要 LAB-542")
    plan = (((1,), 5), ((6,), 4), ((10,), 3))
    claim = Fraction(5, 12)
    reads = []

    def probe(point):
        reads.append(point)
        return point == (1,)

    status, used = stop(12, 0, plan, claim, 1, probe)
    if (status, used, reads) != ("pending", 1, [(1,)]):
        raise ValueError("首组命中后预算用尽，应保留待核实状态")
    remaining = tuple(weight for _, weight in plan[used:])
    pair = witness(12, plan[0][1], remaining, claim)
    if pair != ((False, False), (False, True)):
        raise ValueError("两份假设都要保留实测的首组命中，只补全未查部分")
    return ("首组命中是实测结果。余下两组都未命中时为 5/12，仅末组命中时为 8/12，均为假设。",)


def receipt_peakmust_scene(policy, case):
    if case == "checkpoint-peakmust-demo":
        return ("两组权重都为 2，恰好需要再命中权重 2。某个例子选中第二组，"
                "这能证明第二组必须命中吗？两组能同时命中吗？",)
    required = policy.required_peak_outcomes
    if required is None:
        raise ValueError("需要 LAB-544")
    if case == "checkpoint-peakmust-pair":
        if required(4, 0, (2, 2), Fraction(1, 2)) != (None, None):
            raise ValueError("两项都可替换，不能指定其中一项必须命中")
        if required(4, 0, (2, 2), Fraction(1, 4)) is not None:
            raise ValueError("无解与两项均未定要分开表示")
        return ("命中一组即可达到 1/2，两项各自未定。目标改为 1/4 后无解。",)
    witness = policy.witness_pending_peaks
    if witness is None:
        raise ValueError("需要 LAB-543")
    args = (16, 0, (7, 4, 2, 2, 1), Fraction(11, 16))
    pair = witness(*args)
    if pair != ((True, False, True, True, False), (False,) * 5):
        raise ValueError("先核对按字典序选出的支持和反驳假设")
    fixed = required(*args)
    if fixed != (True, None, None, None, False):
        raise ValueError("权重 4 可以替换两项权重 2，不能把示例中间三项当成必要条件")
    return ("若报告成立，权重 7 必须命中，权重 1 必须未命中。中间三项有两种搭配，仍需取证。",)


def receipt_peakcore_scene(policy, case):
    if case == "checkpoint-peakcore-demo":
        return ("两组权重都为 2，报告要求恰好命中一组。两条记录分别证明各自命中。"
                "只引用其中一条足以反驳报告吗？",)
    reduce = policy.reduce_peak_conflict
    if reduce is None:
        raise ValueError("需要 LAB-545")
    if case == "checkpoint-peakcore-order":
        def feasible(group):
            return 8 not in group and not {1, 2, 4} <= group

        if reduce((4, 8, 1, 2), feasible) != (1, 2, 4):
            raise ValueError("先试删 8，余下三条仍然矛盾")
        return ("按指定顺序保留 1、2、4。三条都不可再删，但单独引用 8 也能反驳报告。",)
    required = policy.required_peak_outcomes
    if required is None:
        raise ValueError("需要 LAB-544")
    weights = {1: 2, 2: 2, 3: 5}
    facts = {1: True, 2: True, 3: False}
    claim = Fraction(2, 9)
    if required(9, 0, (2, 2, 5), claim) != (None, None, False):
        raise ValueError("两个等权组合各自都可能命中")

    def compatible(group):
        hit = sum(weights[i] for i in group if facts[i])
        remaining = tuple(w for i, w in weights.items() if i not in group)
        return required(9, hit, remaining, claim) is not None

    if reduce(tuple(facts), compatible) != (1, 2):
        raise ValueError("两条命中记录合起来才推翻报告，第三条无需引用")
    return ("记录 1 和 2 同时命中，合计权重 4 已超过目标 2。记录 3 可从说明中省去。",)


def receipt_peakplan_scene(policy, case):
    if case == "checkpoint-peakplan-demo":
        return ("证据 1 和 2 共同造成矛盾，2 和 3 也共同造成矛盾。复查费分别为 2、3、2。"
                "每次都挑当前最便宜的一条，最终会花多少？",)
    plan = policy.plan_peak_rechecks
    if plan is None:
        raise ValueError("需要 LAB-546")
    if case == "checkpoint-peakplan-tie":
        def core(remaining):
            return next((c for c in ((1, 2), (2, 3)) if set(c) <= remaining), None)

        if plan({1: 1, 2: 2, 3: 1}, core) != (2,):
            raise ValueError("两份计划都花费 2，优先复查条数更少的计划")
        return ("复查 2 与复查 1、3 同价，前者只需核对一条。",)
    reduce = policy.reduce_peak_conflict
    if reduce is None:
        raise ValueError("需要 LAB-545")
    history = []

    def feasible(group):
        return not ({1, 2} <= group or {2, 3} <= group)

    def inspect(remaining):
        history.append(remaining)
        return reduce(tuple(sorted(remaining)), feasible)

    result = plan({1: 2, 2: 3, 3: 2}, inspect)
    if result != (2,) or history != [{1, 2, 3}, {2, 3}, {1, 3}]:
        raise ValueError("首次排除 1 后还会发现第二组矛盾，应继续比较候选计划的总费用")
    return ("复查 2 的费用为 3，低于分别复查 1 和 3 的费用 4。仍需核实原始证据。",)


def receipt_peakcost_scene(policy, case):
    if case == "checkpoint-peakcost-demo":
        return ("两组矛盾都包含证据 2，复查它只需 3。若每组各申报 2 的费用下界，"
                "相加得到 4，哪里重复计算了？",)
    verify = policy.verify_peak_cost
    if verify is None:
        raise ValueError("需要 LAB-547")
    costs = {1: 2, 2: 3, 3: 2}
    groups = (frozenset({1, 2}), frozenset({2, 3}))

    def core(remaining):
        return next((tuple(sorted(g)) for g in groups if g <= remaining), None)

    def feasible(remaining):
        return core(remaining) is None

    if case == "checkpoint-peakcost-overlap":
        proof = ((g, Fraction(2)) for g in groups)
        if verify(costs, (1, 3), proof, feasible) != "invalid":
            raise ValueError("合计恰好等于计划费用也要检查共享编号 2 的份额")
        return ("证据 2 被分摊了 4，超过费用 3，不能据此证明计划最优。",)
    plan = policy.plan_peak_rechecks
    if plan is None:
        raise ValueError("需要 LAB-546")
    chosen = plan(costs, core)
    if chosen != (2,):
        raise ValueError("先核对最低费用计划")
    for share, expected in ((Fraction(1), "inconclusive"), (Fraction(3, 2), "optimal")):
        if verify(costs, chosen, ((g, share) for g in groups), feasible) != expected:
            raise ValueError("下界从 2 提升到 3 后才与计划费用相等")
    return ("同一份计划，第一份证明只能保证至少花费 2。第二份证明将下界提高到 3，确认费用最低。",)


def receipt_reprice_scene(policy, case):
    if case == "checkpoint-reprice-demo":
        return ("计划只复查证据 2，证明却要求证据 1 和 3 各承担 3/2。"
                "若证据 1 的报价从 2 降到 1，计划没变，证明还能沿用吗？",)
    reprice = policy.reprice_peak_proof
    if reprice is None:
        raise ValueError("需要 LAB-548")
    costs = {1: 2, 2: 3, 3: 2}
    plan = (2,)
    groups = (frozenset({1, 2}), frozenset({2, 3}))
    proof = tuple((g, Fraction(3, 2)) for g in groups)
    if case == "checkpoint-reprice-recover":
        updates = (((1, 1), (3, 1)), ((1, 2),), ((3, 2),))
        if list(reprice(costs, plan, iter(proof), iter(updates))) != ["invalid", "invalid", "optimal"]:
            raise ValueError("两个编号超额，只修复一个还不能恢复证明")
        return ("第三批修复最后一个超额编号，原证明恢复有效。",)
    verify = policy.verify_peak_cost
    if verify is None:
        raise ValueError("需要 LAB-547")
    updates = (((2, 4),), ((1, 1),), ((1, 2), (2, 5), (2, 3)))
    current = costs.copy()
    expected = []
    for batch in updates:
        current.update(batch)
        expected.append(verify(current.copy(), plan, iter(proof),
                               lambda remaining: not any(g <= remaining for g in groups)))
    if expected != ["inconclusive", "invalid", "optimal"]:
        raise ValueError("先检查每批调价后的完整证明")
    if list(reprice(costs, plan, iter(proof), iter(updates))) != expected:
        raise ValueError("增量判断必须与逐批完整核验一致")
    return ("计划涨价后下界不足，其他证据降价后证明失效，末批恢复最优性证明。",)


def receipt_rescale_scene(policy, case):
    if case == "checkpoint-rescale-demo":
        return ("两组矛盾各承担 3/2，都涉及证据 2。证据 2 的复查费调整为 4。"
                "只看这个编号，两个份额最多能一起放大到原来的几倍？",)
    scale = policy.rescale_peak_proof
    if scale is None:
        raise ValueError("需要 LAB-549")
    groups = (frozenset({1, 2}), frozenset({2, 3}))
    proof = tuple((g, Fraction(3, 2)) for g in groups)
    if case == "checkpoint-rescale-tight":
        result = scale({1: 1, 2: 3, 3: 2}, iter(proof))
        if result != (Fraction(2, 3), 2, (1,)):
            raise ValueError("编号 1 限制缩放，合计下界只计每组一次")
        return ("等比缩小后下界为 2。若分别分配 1 和 2，两组仍可共同证明下界 3。",)
    reprice = policy.reprice_peak_proof
    verify = policy.verify_peak_cost
    if reprice is None or verify is None:
        raise ValueError("需要 LAB-547 和 LAB-548")
    costs = {1: 2, 2: 3, 3: 2}
    batch = ((2, 4),)
    if list(reprice(costs, (2,), iter(proof), iter((batch,)))) != ["inconclusive"]:
        raise ValueError("旧证明下界仍为 3，不能确认新费用 4 最低")
    costs = costs | dict(batch)
    result = scale(costs, iter(proof))
    if result != (Fraction(4, 3), 4, (1, 2, 3)):
        raise ValueError("放大后应列出所有达到费用上限的编号")
    adjusted = ((g, share * result[0]) for g, share in proof)
    if verify(costs, (2,), adjusted, lambda rest: not any(g <= rest for g in groups)) != "optimal":
        raise ValueError("请用调价后的费用重新核验调整过的证明")
    return ("两个份额分别从 3/2 增至 2，核验后确认复查编号 2 的新费用 4 仍为最低。",)


def receipt_rebalance_scene(policy, case):
    if case == "checkpoint-rebalance-demo":
        return ("四个编号各有额度 2，矛盾对为 (1, 3)、(1, 4)、(2, 3)。"
                "把第一对分满后还有哪对能分？换一种顺序能否提高下界？",)
    rebalance = policy.rebalance_peak_proof
    if rebalance is None:
        raise ValueError("需要 LAB-550")
    if case == "checkpoint-rebalance-reroute":
        pairs = ((1, 3), (2, 3), (1, 4))
        if rebalance({1: 3, 2: 2}, {3: 4, 4: 1}, pairs) != (2, 2, 1):
            raise ValueError("第一对需让出一份额度，才能同时用满两侧额度")
        return ("第一对保留 2 份，另外两对分别分到 2 和 1，下界提高至 5。",)
    scale = policy.rescale_peak_proof
    verify = policy.verify_peak_cost
    if scale is None or verify is None:
        raise ValueError("需要 LAB-547 和 LAB-549")
    left, right = {1: 1, 3: 2}, {2: 3}
    costs = left | right
    pairs = ((1, 2), (3, 2))
    groups = tuple(map(frozenset, pairs))
    if scale(costs, ((g, Fraction(3, 2)) for g in groups)) != (Fraction(2, 3), 2, (1,)):
        raise ValueError("请先核对等比缩放的下界")
    amounts = rebalance(left, right, pairs)
    if amounts != (1, 2):
        raise ValueError("请检查编号 3 的闲置额度")
    proof = ((g, Fraction(v)) for g, v in zip(groups, amounts) if v)
    if verify(costs, (2,), proof, lambda rest: not any(g <= rest for g in groups)) != "optimal":
        raise ValueError("重新分配后应能证明复查编号 2 的费用最低")
    return ("等比缩放只能证明下界 2。重新分配后下界为 3，与复查编号 2 的费用相等。",)


def receipt_cut_scene(policy, case):
    if case == "checkpoint-cut-demo":
        return ("左侧编号 8 和右侧编号 2 互相矛盾，费用都是 3，已分配 3 份。"
                "若优先减少右侧复查，应该选谁？编号大小会影响选择吗？",)
    recover = policy.recover_peak_plan
    if recover is None:
        raise ValueError("需要 LAB-551")
    if case == "checkpoint-cut-gap":
        pairs = ((2, 3), (1, 3), (1, 4))
        if recover({1: 1, 2: 2}, {3: 1, 4: 2}, pairs, (0, 1, 0)) is not None:
            raise ValueError("检查从 2 经 3、1 到 4 的增广路径")
        return ("下界只有 1，无法同时覆盖互不相交的 (2, 3) 和 (1, 4)，需重新分配。",)
    rebalance, verify = policy.rebalance_peak_proof, policy.verify_peak_cost
    if rebalance is None or verify is None:
        raise ValueError("需要 LAB-547 和 LAB-550")
    left, right = {1: 1, 2: 2, 5: 1}, {3: 1, 4: 2}
    pairs = ((2, 3), (1, 3), (5, 4))
    shares = rebalance(left, right, pairs)
    if shares not in ((1, 0, 1), (0, 1, 1)):
        raise ValueError("请检查 LAB-550 的份额分配")
    plan = recover(left, right, pairs, shares)
    if plan != (3, 5):
        raise ValueError("请检查两个连通分量各自的复查选择")
    groups = tuple(map(frozenset, pairs))
    proof = ((g, Fraction(v)) for g, v in zip(groups, shares) if v)
    if verify(left | right, plan, proof, lambda rest: not any(g <= rest for g in groups)) != "optimal":
        raise ValueError("计划费用应与证明下界相等")
    return ("复查编号 3 和 5 即可覆盖全部矛盾。核验通过，最低费用为 2。",)


def receipt_roles_scene(policy, case):
    if case == "checkpoint-roles-demo":
        return ("两条费用同为 3 的证据互相矛盾。Agent 选了左侧复查。"
                "报告能写成左侧必须复查吗？两条都跳过又会怎样？",)
    classify = policy.classify_peak_reviews
    if classify is None:
        raise ValueError("需要 LAB-552")
    pairs = ((1, 3), (2, 3), (2, 4))
    if case == "checkpoint-roles-chain":
        roles = classify({1: 1, 2: 1}, {3: 2, 4: 1}, pairs, (1, 1, 0))
        if roles != ({1, 2}, set(), {3, 4}):
            raise ValueError("请检查零份额矛盾对 (2, 4) 如何影响编号 1")
        return ("编号 1 和 2 都必须复查。即使编号 3 的额度用满，也不能据此判定它可选。",)
    recover = policy.recover_peak_plan
    if recover is None:
        raise ValueError("需要 LAB-551")
    args = ({1: 2, 2: 1}, {3: 1, 4: 1}, pairs, (1, 0, 1))
    plan = recover(*args)
    if plan != (2, 3):
        raise ValueError("请检查同价时右侧集合最小的方案")
    if classify(*args) != ({3}, {2, 4}, {1}):
        raise ValueError("请比较计划 (2, 3) 和 (3, 4) 的共同选择")
    return ("本次复查 2 和 3。所有最低费用计划都复查 3，另从 2 和 4 中选一个，均保留 1。",)


def receipt_pins_scene(policy, case):
    if case == "checkpoint-pins-demo":
        return ("两条证据互相矛盾，复查费分别为 4 和 2。原预算为 2。"
                "如果用户要保留便宜的那条，Agent 还能在预算内消除矛盾吗？",)
    constrain = policy.constrain_peak_plan
    if constrain is None:
        raise ValueError("需要 LAB-553")
    if case == "checkpoint-pins-budget":
        args = ({8: 4}, {9: 2}, ((8, 9),), (2,))
        if constrain(*args, frozenset(), frozenset({9})) is not None:
            raise ValueError("保留编号 9 将超出原预算")
        if constrain(*args, frozenset({9}), frozenset({8})) != {9}:
            raise ValueError("复查编号 9 可满足调整后的要求")
        return ("保留 9 会让费用升到 4。改为保留 8、复查 9，费用仍为 2。",)
    classify = policy.classify_peak_reviews
    if classify is None:
        raise ValueError("需要 LAB-552")
    args = ({1: 1, 2: 1, 3: 1}, {4: 1, 5: 1, 6: 1},
            ((1, 4), (1, 5), (2, 5), (2, 6), (3, 6)), (1, 0, 1, 0, 1))
    required, optional, excluded = classify(*args)
    if required or excluded or optional != set(range(1, 7)):
        raise ValueError("请先检查每个编号能否单独跳过")
    for keep, expected in (({1, 6}, None), ({3, 4}, {1, 2, 6})):
        if constrain(*args, frozenset(), frozenset(keep)) != expected:
            raise ValueError("请检查保留要求沿矛盾链的传播及同价选择")
    return ("六条证据均可单独跳过。预算 3 下不能同时保留 1 和 6，"
            "但能同时保留 3 和 4，复查 1、2、6。",)


def receipt_chain_scene(policy, case):
    if case == "checkpoint-chain-demo":
        return ("左侧 8 复查费为 4，右侧 9 为 2，两者矛盾且分到 2 份。"
                "用户要跳过 9。预算 2 迫使谁也必须跳过？",)
    explain = policy.explain_peak_conflict
    if explain is None:
        raise ValueError("需要 LAB-554")
    if case == "checkpoint-chain-tie":
        pairs = ((1, 6), (3, 6), (3, 7), (1, 5), (2, 5), (2, 7), (1, 4), (8, 7))
        shares = (0, 1, 0, 0, 1, 0, 1, 1)
        chain = explain({1: 1, 2: 1, 3: 1, 8: 1}, {4: 1, 5: 1, 6: 1, 7: 1},
                        pairs, shares, frozenset(), frozenset({1, 7}))
        if chain != (1, 5, 2, 7):
            raise ValueError("同长冲突链要比较字典序，请检查第二个编号")
        return ("跳过 1 迫使复查 5，因而跳过 2，进而必须复查 7，与跳过 7 的要求冲突。",)
    constrain = policy.constrain_peak_plan
    if constrain is None:
        raise ValueError("需要 LAB-553")
    args = ({1: 1, 2: 1, 3: 1}, {4: 1, 5: 1, 6: 1},
            ((1, 4), (1, 5), (2, 5), (2, 6), (3, 6)), (1, 0, 1, 0, 1), frozenset())
    for keep, plan, chain in (({1, 6}, None, (1, 5, 2, 6)), ({3, 4}, {1, 2, 6}, None)):
        request = (*args, frozenset(keep))
        if constrain(*request) != plan:
            raise ValueError("请先核对 LAB-553 的预算判断")
        if explain(*request) != chain:
            raise ValueError("冲突链必须解释当前要求，可行时不应报告冲突")
    return ("保留 1 和 6 的冲突链为 1 → 5 → 2 → 6。改为保留 3 和 4 后，预算内可行。",)


def receipt_relief_scene(policy, case):
    if case == "checkpoint-relief-demo":
        return ("保留 1 与保留 5 冲突，保留 1 与保留 6 也冲突。"
                "若只撤回保留 5，另一条冲突会消失吗？",)
    suggest = policy.suggest_peak_relief
    if suggest is None:
        raise ValueError("需要 LAB-555")
    if case == "checkpoint-relief-overlap":
        def explain(review, keep):
            return (8,) if 8 in review else None

        if suggest(frozenset({8}), frozenset({8}), explain) != {("review", 8)}:
            raise ValueError("预算限制仍在，请分别试算同一编号的两类要求")
        return ("预算要求跳过 8。可建议撤回复查 8 的要求，撤回保留要求仍会超支。",)
    explain_chain = policy.explain_peak_conflict
    if explain_chain is None:
        raise ValueError("需要 LAB-554")
    args = ({1: 1, 2: 1, 3: 1}, {4: 1, 5: 1, 6: 1},
            ((1, 4), (1, 5), (2, 5), (2, 6), (3, 6)), (1, 0, 1, 0, 1))
    options = suggest(frozenset(), frozenset({1, 5, 6}), lambda r, k: explain_chain(*args, r, k))
    if options != {("keep", 1)}:
        raise ValueError("撤回保留 5 后，保留 1 和 6 仍有冲突")
    return ("唯一可行的单项建议是撤回保留 1 的要求。等待用户选择，原要求未变。",)


def receipt_penalty_scene(policy, case):
    if case == "checkpoint-penalty-demo":
        return ("保留 1 分别与保留 5、6 冲突。撤回三项的影响分依次为 5、1、2。"
                "最多撤回一项和最多撤回两项时，哪种建议影响最小？",)
    rank = policy.rank_peak_relief
    if rank is None:
        raise ValueError("需要 LAB-556")
    a, b, c = ("keep", 1), ("keep", 5), ("keep", 6)
    review, keep = frozenset(), frozenset({1, 5, 6})
    if case == "checkpoint-penalty-locked":
        def explain(r, k):
            if 1 not in k:
                raise ValueError("保留 1 受保护，不能试删")
            return next(((1, i) for i in (5, 6) if i in k), None)

        if rank(review, keep, {b: 1, c: 2}, 1, explain) is not None:
            raise ValueError("只撤回一项无法同时解除两处冲突")
        return ("保留 1 受保护，撤回一项仍有冲突。当前限制内无解。",)
    chain = policy.explain_peak_conflict
    if chain is None:
        raise ValueError("需要 LAB-554")
    args = ({1: 1, 2: 1, 3: 1}, {4: 1, 5: 1, 6: 1},
            ((1, 4), (1, 5), (2, 5), (2, 6), (3, 6)), (1, 0, 1, 0, 1))
    for limit, expected in ((1, (a,)), (2, (b, c))):
        result = rank(review, keep, {a: 5, b: 1, c: 2}, limit, lambda r, k: chain(*args, r, k))
        if result != expected:
            raise ValueError("请按撤回条数限制比较可行建议的总影响分")
    return ("限一项时建议撤回保留 1，影响 5 分。限两项时建议撤回保留 5 和 6，"
            "合计 3 分。两种方案均未执行。",)


def receipt_meter_scene(policy, case):
    if case == "checkpoint-meter-demo":
        return ("只剩一次试算。首次查询可行，随后搜索器再次查询相同要求。"
                "第二次查询是否应中断？若改查另一组要求呢？",)
    meter = policy.meter_peak_trials
    if meter is None:
        raise ValueError("需要 LAB-557")
    calls = []

    def explain(review, keep):
        calls.append((review, keep))
        return (1, 5) if {1, 5} <= keep else None

    if case == "checkpoint-meter-cache":
        def search(trial):
            for _ in range(2):
                if trial(frozenset(), frozenset({1})) is not None:
                    raise ValueError("单独保留 1 应可行")
            return ()

        if meter(search, explain, 1) != ("found", (), 1) or len(calls) != 1:
            raise ValueError("可行结果 None 也应缓存，空建议表示无需调整")
        return ("两次查询只用一次额度，原要求可行，无需撤回。",)
    rank = policy.rank_peak_relief
    if rank is None:
        raise ValueError("需要 LAB-556")

    def search(trial):
        return rank(frozenset(), frozenset({1, 5}), {("keep", 5): 1}, 1, trial)

    if meter(search, explain, 1) != ("exhausted", None, 1) or len(calls) != 1:
        raise ValueError("只查过原要求，不能断言无解")
    calls.clear()
    if meter(search, explain, 2) != ("found", (("keep", 5),), 2) or len(calls) != 2:
        raise ValueError("新一轮应独立计数，并验证撤回保留 5 的建议")
    return ("一次额度只能发现冲突。新一轮两次试算确认可以建议撤回保留 5。",)


def receipt_prefix_scene(policy, case):
    from .lab558_replay_peak_trials import ReplayMismatch

    if case == "checkpoint-prefix-demo":
        return ("上次依次查询 A、B、A，本次先查询 B。虽然记录里有 B 的答案，"
                "还能确认搜索沿着原路径执行吗？",)
    replay = policy.replay_peak_trials
    if replay is None:
        raise ValueError("需要 LAB-558")
    empty, both, one = frozenset(), frozenset({1, 5}), frozenset({1})
    history = ((empty, both, (1, 5)),)
    calls = []

    def live(review, keep):
        calls.append((review, keep))
        return None

    if case == "checkpoint-prefix-drift":
        resume = replay(lambda trial: trial(empty, one), "v1", "v1", history)
        try:
            resume(live)
        except ReplayMismatch:
            if calls:
                raise ValueError("发现偏移前不应消耗试算额度")
            return ("首条查询已变，停止回放，未消耗新额度。",)
        raise ValueError("查询顺序发生变化时应拒绝回放")
    meter = policy.meter_peak_trials
    if meter is None:
        raise ValueError("需要 LAB-557")

    def search(trial):
        if trial(empty, both) != (1, 5) or trial(empty, one) is not None:
            raise ValueError("请核对历史冲突与新增试算的返回值")
        return (("keep", 5),)

    resume = replay(search, "v1", "v1", history)
    if meter(resume, live, 1) != ("found", (("keep", 5),), 1) or calls != [(empty, one)]:
        raise ValueError("只应为历史之后的新查询消耗一次额度")
    return ("回放原冲突后，仅新增一次试算，确认可建议撤回保留 5。",)


def receipt_record_scene(policy, case):
    if case == "checkpoint-record-demo":
        return ("搜索依次查询 A、A、B。第二次 A 命中缓存，B 因额度耗尽而中断。"
                "重启时应按什么顺序回放？",)
    record = policy.record_peak_trials
    if record is None:
        raise ValueError("需要 LAB-559")
    empty, both, one = frozenset(), frozenset({1, 5}), frozenset({1})
    if case == "checkpoint-record-failure":
        error = OSError("日志写入失败")
        attempts = []

        def reject(entry):
            attempts.append(entry)
            raise error

        def probe(trial):
            trial(empty, one)
            raise ValueError("日志写入失败后不得交付结果")

        try:
            record(probe, reject)(lambda r, k: None)
        except OSError as exc:
            if exc is error and attempts == [(empty, one, None)]:
                return ("可行结果未写入，已中断搜索，未交付该结果。",)
            raise ValueError("应只追加一次并保留原异常") from exc
        raise ValueError("请传播日志写入异常")
    meter, replay = policy.meter_peak_trials, policy.replay_peak_trials
    if meter is None or replay is None:
        raise ValueError("需要 LAB-557 和 LAB-558")
    log, calls = [], []

    def search(trial):
        for _ in range(2):
            if trial(empty, both) != (1, 5):
                raise ValueError("原要求应有冲突")
        if trial(empty, one) is not None:
            raise ValueError("仅保留 1 应可行")
        return (("keep", 5),)

    def live(r, k):
        calls.append((r, k))
        return (1, 5) if k == both else None

    if meter(record(search, log.append), live, 1) != ("exhausted", None, 1):
        raise ValueError("首轮应因额度不足而中断")
    if log != [(empty, both, (1, 5))] * 2 or calls != [(empty, both)]:
        raise ValueError("缓存命中也要记录，中断的查询不能记录")
    resume = replay(search, "v1", "v1", tuple(log))
    if meter(resume, live, 1) != ("found", (("keep", 5),), 1) or calls != [(empty, both), (empty, one)]:
        raise ValueError("第二轮应仅试算剩余查询")
    return ("首轮实际试算一次，记录两次逻辑查询。回放两条记录后，再试算一次得到建议。",)


def receipt_extend_scene(policy, case):
    from .lab560_extend_peak_history import HistoryConflict

    if case == "checkpoint-extend-demo":
        return ("日志已有 A、B，本轮依次交付 A、B、A。最后一个 A 是否要写入？"
                "如果按内容去重，下次恢复会漏掉哪次查询？",)
    extend = policy.extend_peak_history
    if extend is None:
        raise ValueError("需要 LAB-560")
    empty, both, one = frozenset(), frozenset({1, 5}), frozenset({1})
    first, second = (empty, both, (1, 5)), (empty, one, None)
    log = [first]

    def append(index, record):
        if index != len(log):
            raise ValueError("请使用日志绝对位置")
        log.append(record)

    if case == "checkpoint-extend-conflict":
        try:
            extend(tuple(log), lambda emit: emit((empty, both, None)), append)
        except HistoryConflict:
            if log != [first]:
                raise ValueError("前缀冲突时不应追加")
            return ("查询参数相同，但冲突链变成了可行结果。停止追加，原日志未变。",)
        raise ValueError("必须比对历史结果")
    replay, record = policy.replay_peak_trials, policy.record_peak_trials
    if replay is None or record is None:
        raise ValueError("需要 LAB-558 和 LAB-559")
    interrupted = TimeoutError("第三次查询中断")
    calls = []

    def search(trial):
        for r, k, expected in (first, second, first):
            if trial(r, k) != expected:
                raise ValueError("试算结果与预期不符")
        return ()

    def live(r, k):
        calls.append((r, k))
        if len(calls) == 2:
            raise interrupted
        return (1, 5) if k == both else None

    def attempt():
        history = tuple(log)

        def run(emit):
            logged = record(search, emit)
            return replay(logged, "v1", "v1", history)(live)

        return extend(history, run, append)

    try:
        attempt()
    except TimeoutError as exc:
        if exc is not interrupted:
            raise
    else:
        raise ValueError("首次恢复应在第三条查询中断")
    if log != [first, second] or attempt() != ((), 3) or log != [first, second, first]:
        raise ValueError("恢复时应跳过已写前缀，保留末尾重复查询")
    if calls != [(empty, one), (empty, both), (empty, both)]:
        raise ValueError("已提交的前缀不应重新试算")
    return ("两轮恢复各追加一条，最终日志为 A、B、A。中断时已写入的 B 无需重算。",)


def receipt_intern_scene(policy, case):
    from .lab561_intern_peak_trials import TrialDrift

    if case == "checkpoint-intern-demo":
        return ("日志为 A、B、A、A，位置从 0 开始。若重复项直接指向首次完整记录，"
                "末尾两项各写哪个位置？",)
    intern = policy.intern_peak_trials
    if intern is None:
        raise ValueError("需要 LAB-561")
    empty = frozenset()
    a = (empty, frozenset({1}), None)
    b = (empty, frozenset({1, 5}), (1, 5))
    writes = []

    def append(index, payload):
        writes.append((index, payload))

    if case == "checkpoint-intern-drift":
        write = intern((a,), append)
        try:
            write(1, (a[0], a[1], (1,)))
        except TrialDrift:
            write(1, a)
            if writes != [(1, 0)]:
                raise ValueError("拒绝冲突后应保留位置 1，引用位置 0")
            return ("相同查询出现不同结果，已拒绝。原位置仍可接收正确记录。",)
        raise ValueError("历史里的 None 也是已知结果")
    extend = policy.extend_peak_history
    if extend is None:
        raise ValueError("需要 LAB-560")
    history = (a, a)

    def run(emit):
        for entry in (a, a, b, a, b):
            emit(entry)
        return ()

    if extend(history, run, intern(history, append)) != ((), 5):
        raise ValueError("引用也占一个逻辑位置")
    if writes != [(2, b), (3, 0), (4, 2)]:
        raise ValueError("请核对跨恢复边界的首次出现位置")
    return ("跳过两条旧记录，追加完整 B、引用 0、引用 2。五次逻辑查询只需两条完整记录。",)


def receipt_expand_scene(policy, case):
    from .lab562_expand_peak_trials import BadTrialRow

    if case == "checkpoint-expand-demo":
        return ("载荷依次是完整记录 A、引用 0、完整记录 B、引用 1。"
                "最后一条直接指向完整记录吗？若想复用 B 应填写哪个位置？",)
    expand = policy.expand_peak_trials
    if expand is None:
        raise ValueError("需要 LAB-562")
    a = (frozenset(), frozenset({1}), None)
    b = (frozenset(), frozenset({1, 5}), (1, 5))
    if case == "checkpoint-expand-indirect":
        reads = []

        def rows():
            for i, value in enumerate((a, 0, b, 1, 2)):
                reads.append(i)
                yield i, value

        output = expand(rows())
        if (next(output), next(output), next(output)) != (a, a, b):
            raise ValueError("应先还原三条有效记录")
        try:
            next(output)
        except BadTrialRow as exc:
            if exc.args != (3,) or reads != [0, 1, 2, 3]:
                raise ValueError("应停在位置 3，不能预读位置 4") from exc
            return ("位置 3 引用了位置 1 的引用，已停止。前三条有效，位置 4 尚未读取。",)
        raise ValueError("不能接受间接引用")
    intern = policy.intern_peak_trials
    if intern is None:
        raise ValueError("需要 LAB-561")
    rows = []
    write = intern((), lambda i, value: rows.append((i, value)))
    history = (a, a, b, b, a)
    for i, entry in enumerate(history):
        write(i, entry)
    if rows != list(enumerate((a, 0, b, 2, 0))):
        raise ValueError("请先核对完整记录的绝对位置")
    if tuple(expand(iter(rows))) != history:
        raise ValueError("压缩和展开必须保留全部查询及其顺序")
    return ("两条完整记录和三条直接引用还原为 A、A、B、B、A，顺序与结果一致。",)


def receipt_relocate_scene(policy, case):
    if case == "checkpoint-relocate-demo":
        return ("原日志载荷为 A、B、引用 1、引用 0、引用 1。只保留后三行，"
                "哪些引用需要改写成完整记录？末行现在应引用哪里？",)
    relocate = policy.relocate_peak_trials
    if relocate is None:
        raise ValueError("需要 LAB-563")
    empty = frozenset()
    a = (empty, frozenset({1}), None)
    b = (empty, frozenset({1, 5}), (1, 5))
    reads = []

    def fetch(index):
        reads.append(index)
        return {0: a, 1: b}[index]

    if case == "checkpoint-relocate-collision":
        rows = relocate(2, enumerate((1, 0, 1), 2), fetch)
        if list(rows) != [(0, b), (1, a), (2, 0)] or reads != [1, 0]:
            raise ValueError("旧位置 1 与新位置 1 对应不同记录")
        return ("旧位置 1 的 B 已移至新位置 0。末行引用 0，不能沿用旧编号 1。",)
    expand = policy.expand_peak_trials
    if expand is None:
        raise ValueError("需要 LAB-562")
    c = (frozenset({2}), empty, None)
    moved = relocate(3, enumerate((1, c, 0, 1, 4, 0), 3), fetch)
    if tuple(expand(moved)) != (b, c, a, b, c, a) or reads != [1, 0]:
        raise ValueError("请核对跨边界引用与片段内引用的重定位")
    return ("只回查两条旧记录，片段可独立还原为 B、C、A、B、C、A。",)


def receipt_splice_scene(policy, case):
    from .lab564_splice_peak_trials import SpliceConflict

    if case == "checkpoint-splice-demo":
        return ("左段为 A、B、引用 0，右段从全局位置 1 开始，为 B、引用 0。"
                "两段末尾的整数相同，展开后是否一致？",)
    splice = policy.splice_peak_trials
    if splice is None:
        raise ValueError("需要 LAB-564")
    empty = frozenset()
    a = (empty, frozenset({1}), None)
    b = (empty, frozenset({1, 5}), (1, 5))
    if case == "checkpoint-splice-conflict":
        right = iter((b, 0, a))
        try:
            list(splice((a, b, 0), 1, right))
        except SpliceConflict as exc:
            if exc.args != (2,) or next(right, None) != a:
                raise ValueError("应停在全局位置 2，保留后续输入") from exc
            return ("全局位置 2 的两个引用 0 分别代表 A 和 B，拒绝接续。",)
        raise ValueError("不能只比较引用数字")
    relocate, expand = policy.relocate_peak_trials, policy.expand_peak_trials
    if relocate is None or expand is None:
        raise ValueError("需要 LAB-562 和 LAB-563")
    c = (frozenset({2}), empty, None)
    left = (a, b, 1)
    right = relocate(1, enumerate((b, 1, 0, 1, c, 5, 0), 1), {0: a}.__getitem__)
    suffix = tuple(splice(left, 1, (payload for _, payload in right)))
    if suffix != tuple(enumerate((0, 1, c, 5, 0), 3)):
        raise ValueError("请核对重叠区长度和全局首次位置")
    merged = (*enumerate(left), *suffix)
    if tuple(expand(iter(merged))) != (a, b, b, a, b, c, c, a):
        raise ValueError("合并后的逻辑查询顺序有误")
    return ("核对两条重叠记录后只追加五条，独立解码得到 A、B、B、A、B、C、C、A。",)


def receipt_stage_scene(policy, case):
    if case == "checkpoint-stage-demo":
        return ("清单要求新增一行。拼接器刚交付这一行，还没有报告结束。"
                "此时发布会漏掉哪些错误？",)
    stage = policy.stage_peak_trials
    if stage is None:
        raise ValueError("需要 LAB-565")
    a = (frozenset(), frozenset({1}), None)
    b = (frozenset(), frozenset({1, 5}), (1, 5))
    pending, visible, events = [], [a], []

    def save(index, payload):
        events.append(index)
        pending.append(payload)

    def publish():
        events.append("publish")
        visible.extend(pending)
        pending.clear()

    def discard():
        events.append("discard")
        pending.clear()

    if case == "checkpoint-stage-late":
        error = OSError("尾部读取失败")

        def late():
            yield 1, b
            raise error

        try:
            stage(1, 2, late(), save, publish, discard)
        except OSError as exc:
            if exc is not error or events != [1, "discard"] or visible != [a] or pending:
                raise ValueError("尾部失败时只能丢弃本轮暂存内容") from exc
            return ("已收到清单要求的一行，但尾部读取失败。暂存已清理，只能回放旧记录 A。",)
        raise ValueError("必须确认流正常结束")
    splice = policy.splice_peak_trials
    if splice is None:
        raise ValueError("需要 LAB-564")
    from .lab564_splice_peak_trials import SpliceConflict

    try:
        rows = splice((a,), 1, iter((b, (a[0], a[1], (1,)))))
        stage(1, 3, rows, save, publish, discard)
    except SpliceConflict as exc:
        if exc.args != (2,) or events != [1, "discard"] or visible != [a] or pending:
            raise ValueError("位置 2 冲突后，位置 1 也不能对外可见") from exc
    else:
        raise ValueError("请保留拼接器的冲突异常")
    events.clear()
    rows = splice((a,), 1, iter((b, a)))
    count = stage(1, 3, rows, save, publish, discard)
    if count != 2 or events != [1, 2, "publish"] or visible != [a, b, 0]:
        raise ValueError("修正后应一次发布两条新记录")
    return ("首轮冲突时日志仍为 A。修正片段后一次发布 B 和引用 0，可回放 A、B、A。",)


def receipt_triage_scene(policy, case):
    if case == "checkpoint-triage-demo":
        return ("同样是两次超时，一次来自两个分片，另一次来自读取和清理。"
                "只看异常类型，能判断暂存区是否清理干净吗？",)
    triage = policy.triage_peak_failure
    if triage is None:
        raise ValueError("需要 LAB-566")
    if case == "checkpoint-triage-pair":
        pair = ExceptionGroup("读取", [TimeoutError(), TimeoutError()])
        if triage(pair, False) != ("retry", (((0,), "transient"), ((1,), "transient"))):
            raise ValueError("两个主操作超时不代表清理失败")
        if triage(pair, True) != ("inspect", (((0,), "transient"), ((1,), "cleanup"))):
            raise ValueError("清理超时应先检查暂存区")
        return ("两个分片超时可建议重试。若第二次超时来自清理，则先检查暂存区。",)
    stage = policy.stage_peak_trials
    if stage is None:
        raise ValueError("需要 LAB-565")
    primary = ExceptionGroup("分片", [TimeoutError(), ValueError()])
    cleanup = ConnectionResetError()
    events = []

    def save(index, payload):
        events.append("stage")
        raise primary

    def discard():
        events.append("discard")
        raise cleanup

    try:
        stage(1, 2, iter(((1, 0),)), save, lambda: events.append("publish"), discard)
    except ExceptionGroup as exc:
        if events != ["stage", "discard"] or exc.exceptions != (primary, cleanup):
            raise ValueError("请核对暂存和清理的异常顺序") from exc
        result = triage(exc, events[-1] == "discard")
        if result != ("inspect", (((0, 0), "transient"), ((0, 1), "invalid"), ((1,), "cleanup"))):
            raise ValueError("请保留主异常内的两条路径和清理异常路径")
        return ("分片超时和数据错误均已定位。清理也失败，建议人工检查，未自动重试。",)
    raise ValueError("暂存和清理均失败时应保留异常组")


def receipt_amplify_scene(policy, case):
    if case == "checkpoint-amplify-demo":
        return ("窗口内只有两次初始请求，重试比例上限为一半。两个分片都超时，"
                "分类器都建议重试。第二个分片还能立即重试吗？",)
    limit = policy.limit_peak_retries
    if limit is None:
        raise ValueError("需要 LAB-567")
    if case == "checkpoint-amplify-expiry":
        events = ((0, "original"), (3, "retry"), (10, "original"), (10, "retry"), (13, "retry"))
        expected = [("original", 1, 0), ("retry", 1, 1), ("original", 1, 1),
                    ("defer", 1, 1), ("retry", 1, 1)]
        if list(limit(iter(events), 10, 1, 1)) != expected:
            raise ValueError("初始请求在第 10 毫秒过期，已放行的重试在第 13 毫秒才过期")
        return ("第 10 毫秒仍需推迟。第 13 毫秒旧重试离开窗口，新建议才可放行。",)
    triage = policy.triage_peak_failure
    if triage is None:
        raise ValueError("需要 LAB-566")
    failures = ((TimeoutError(), False), (ConnectionResetError(), False),
                (ExceptionGroup("暂存", [TimeoutError(), TimeoutError()]), True))
    actions = [triage(error, dirty)[0] for error, dirty in failures]
    if actions != ["retry", "retry", "inspect"]:
        raise ValueError("请先核对分片失败与清理失败的处理建议")
    events = [(0, "original")] * 3 + [(1, action) for action in actions]
    expected = [("original", i, 0) for i in (1, 2, 3)]
    expected.extend([("retry", 3, 1), ("defer", 3, 1), ("inspect", 3, 1)])
    if list(limit(iter(events), 10, 1, 2)) != expected:
        raise ValueError("三个分片共享一个窗口，清理失败仍需检查")
    return ("三次初始请求只允许一次重试。第二条重试建议推迟，清理失败交给人工检查。",)


def receipt_forecast_scene(policy, case):
    if case == "checkpoint-forecast-demo":
        return ("窗口宽 10 毫秒，比例为 1。当前时刻 11，初始请求在 5、9，"
                "已放行重试在 3、7。按过期顺序列出下一次重试能放行的时段。",)
    forecast = policy.forecast_peak_retries
    if forecast is None:
        raise ValueError("需要 LAB-568")
    if case == "checkpoint-forecast-tie":
        if forecast((2, 5, 8), (2, 6), 8, 10, 1, 1) != ((8, 15), (16, 18)):
            raise ValueError("第 12 毫秒两类事件同时过期，不应切断连续区间")
        return ("第 12 毫秒仍能放行。第 15 毫秒需推迟，第 16 至 17 毫秒又可放行。",)
    limit = policy.limit_peak_retries
    if limit is None:
        raise ValueError("需要 LAB-567")
    windows = forecast((5, 9), (3, 7), 11, 10, 1, 1)
    if windows != ((13, 15), (17, 19)):
        raise ValueError("请检查第 15 毫秒初始请求到期后的变化")
    history = ((0, "original"), (3, "retry"), (5, "original"),
               (7, "retry"), (9, "original"))
    for t in (11, 12, 13, 14, 15, 16, 17, 18, 19):
        events = (*history, (t, "retry"))
        decision = list(limit(iter(events), 10, 1, 1))[-1][0]
        expected = "retry" if any(start <= t < stop for start, stop in windows) else "defer"
        if decision != expected:
            raise ValueError(f"第 {t} 毫秒的实际放行判断与预测不符")
    return ("独立试算确认第 13、14、17、18 毫秒可放行。中间两毫秒需推迟。",)


def receipt_burst_scene(policy, case):
    if case == "checkpoint-burst-demo":
        return ("窗口宽 10 毫秒。单次试算在第 13 和 17 毫秒均能放行。"
                "如果已在第 13 毫秒放行一次，第 17 毫秒还应计入这次重试吗？",)
    plan = policy.plan_peak_bursts
    if plan is None:
        raise ValueError("需要 LAB-569")
    if case == "checkpoint-burst-batch":
        result = plan((8, 8, 9, 9), (1, 4, 4), 10, 10, 1, 1, 6)
        if result != (((10, 1), (11, 1), (14, 2)), 2):
            raise ValueError("第 14 毫秒同时释放两个名额，应合并为一批")
        return ("第 10、11 毫秒各安排一条，第 14 毫秒安排两条，剩余两条等待新流量。",)
    forecast, limit = policy.forecast_peak_retries, policy.limit_peak_retries
    if forecast is None or limit is None:
        raise ValueError("需要 LAB-567 和 LAB-568")
    args = ((5, 9), (3, 7), 11, 10, 1, 1)
    windows = forecast(*args)
    if windows != ((13, 15), (17, 19)):
        raise ValueError("请先核对单次试算时段")
    batches, remaining = plan(*args, 2)
    if (batches, remaining) != (((13, 1),), 1):
        raise ValueError("两个候选时段共享同一份额度")
    history = ((0, "original"), (3, "retry"), (5, "original"), (7, "retry"), (9, "original"))
    events = (*history, (batches[0][0], "retry"), (windows[1][0], "retry"))
    if list(limit(iter(events), 10, 1, 1))[-2:] != [("retry", 2, 2), ("defer", 1, 1)]:
        raise ValueError("请在同一条时间线上核对两次放行决定")
    return ("第 13 毫秒放行后，第 17 毫秒额度仍被占用。两条待办只能安排一条。",)


def receipt_deadline_scene(policy, case):
    if case == "checkpoint-deadline-demo":
        return ("第 0、4 毫秒各有一个名额。分片 1 和 9 都已就绪，分别在第 5、1 毫秒过期。"
                "按输入顺序安排会错过谁？",)
    assign = policy.assign_peak_bursts
    if assign is None:
        raise ValueError("需要 LAB-570")
    if case == "checkpoint-deadline-tie":
        jobs = ((8, 0, 3), (1, 1, 3), (7, 0, 2), (0, 0, 1))
        if assign(((1, 2),), jobs) != (None, 1, 1, None):
            raise ValueError("先排除已过期的 0，再按截止时刻和编号选择")
        return ("分片 7 最先到期。分片 1 和 8 同时到期，剩余名额给编号较小的 1。",)
    plan = policy.plan_peak_bursts
    if plan is None:
        raise ValueError("需要 LAB-569")
    jobs = ((8, 10, 20), (1, 10, 15), (7, 10, 11), (2, 10, 15), (4, 10, 14))
    batches, pending = plan((8, 8, 9, 9), (1, 4, 4), 10, 10, 1, 1, len(jobs))
    if batches != ((10, 1), (11, 1), (14, 2)) or pending != 1:
        raise ValueError("请先核对共享窗口可提供的四个名额")
    if assign(batches, jobs) != (None, 14, 10, 14, 11):
        raise ValueError("第 14 毫秒分片 4 已过期，必须提前安排")
    return ("第 10、11 毫秒分别安排 7、4，第 14 毫秒安排 1 和 2。分片 8 暂无名额。",)


def receipt_overload_scene(policy, case):
    if case == "checkpoint-overload-demo":
        return ("第 2、5 毫秒各有一个名额，第 8 毫秒还有五个。"
                "四个分片都必须在第 8 毫秒之前重试，调整顺序能让它们全部赶上吗？",)
    overload = policy.peak_overload
    if overload is None:
        raise ValueError("需要 LAB-571")
    if case == "checkpoint-overload-split":
        slots = ((0, 1), (4, 20), (8, 1))
        jobs = ((1, 0, 1), (2, 0, 1), (3, 8, 9), (4, 8, 9))
        if overload(slots, jobs) != (frozenset(), (0, 1, 1)):
            raise ValueError("两端各缺一个名额，同长同缺口时取靠前的区间")
        return ("两端各有一个分片无法安排，最强单区间只能证明其中一个。",)
    assign = policy.assign_peak_bursts
    if assign is None:
        raise ValueError("需要 LAB-570")
    slots = ((2, 1), (5, 1), (8, 5))
    jobs = ((3, 2, 6), (1, 1, 6), (4, 2, 3), (2, 2, 8), (0, 3, 4))
    schedule = assign(slots, jobs)
    if schedule != (None, 5, 2, None, None):
        raise ValueError("请核对截止时间和同一截止时间的编号顺序")
    missing, witness = overload(slots, jobs)
    if missing != {0} or witness != (0, 2, 2):
        raise ValueError("编号 0 没有候选批次，不能重复算入区间缺口")
    if len(missing) + witness[2] != schedule.count(None):
        raise ValueError("本例的下界应与未安排数量相等")
    return ("编号 0 无候选批次，另四个分片争抢前两个名额。至少三条无法安排，当前计划已达最优。",)


def receipt_deficit_scene(policy, case):
    if case == "checkpoint-deficit-demo":
        return ("三个批次各有一个名额，首尾批次各有两条只能在本批重试的分片。"
                "中间没有分片。分开计算与合并计算分别能证明多少条无法安排？",)
    pack = policy.pack_peak_deficits
    if pack is None:
        raise ValueError("需要 LAB-572")
    slots = ((0, 1), (4, 1), (8, 1))
    jobs = ((1, 0, 1), (2, 0, 1), (3, 8, 9), (4, 8, 9))
    if case == "checkpoint-deficit-merge":
        if pack(slots, jobs + ((5, 4, 5),)) != (frozenset(), ((0, 3, 2),)):
            raise ValueError("中间批次恰好满载，总缺口相同时优先减少证据条数")
        return ("中间批次已满载，用覆盖三个批次的一条证据即可说明缺口为 2。",)
    assign, overload = policy.assign_peak_bursts, policy.peak_overload
    if assign is None or overload is None:
        raise ValueError("需要 LAB-570 和 LAB-571")
    jobs += ((5, 2, 4),)
    schedule = assign(slots, jobs)
    if schedule != (0, None, 8, None, None):
        raise ValueError("请核对首尾批次的编号顺序")
    if overload(slots, jobs) != ({5}, (0, 1, 1)):
        raise ValueError("最强单区间只能证明一个名额缺口")
    missing, spans = pack(slots, jobs)
    if missing != {5} or spans != ((0, 1, 1), (2, 3, 1)):
        raise ValueError("请分别核对首尾缺口，无候选分片单列")
    if len(missing) + sum(gap for _, _, gap in spans) != schedule.count(None):
        raise ValueError("本例的证据总和应与未安排数量一致")
    return ("首尾各缺一个名额，编号 5 无候选。三条未安排均有依据，重新排序无法改善。",)


def receipt_certify_scene(policy, case):
    if case == "checkpoint-certify-demo":
        return ("两个时段各缺一个名额。报告却列了两次第一个时段。"
                "即使缺口总和与未安排数相等，也能据此确认最优吗？",)
    verify = policy.verify_peak_schedule
    if verify is None:
        raise ValueError("需要 LAB-573")
    slots = ((0, 1), (4, 3), (8, 1))
    jobs = ((1, 0, 1), (2, 0, 1), (3, 8, 9), (4, 8, 9), (5, 0, 9), (0, 1, 4))
    if case == "checkpoint-certify-duplicate":
        plan = (None, 0, None, 8, 4, None)
        if verify(slots, jobs, plan, frozenset({0}), ((0, 1, 1),) * 2) != "invalid_proof":
            raise ValueError("同一批次的缺口不能重复计数")
        return ("数字相等，但首批缺口被重复计算。拒绝证据，保留可行计划。",)
    assign, pack = policy.assign_peak_bursts, policy.pack_peak_deficits
    if assign is None or pack is None:
        raise ValueError("需要 LAB-570 和 LAB-572")
    plan = assign(slots, jobs)
    missing, spans = pack(slots, jobs)
    if plan != (0, None, 8, None, 4, None) or (missing, spans) != ({0}, ((0, 1, 1), (2, 3, 1))):
        raise ValueError("请核对分片安排与两段缺口证据")
    if verify(slots, jobs, plan, missing, spans[:1]) != "inconclusive":
        raise ValueError("仅有一段证据时还不能确认最优")
    if verify(slots, jobs, plan, missing, spans) != "optimal":
        raise ValueError("完整证据应能解释全部三条未安排记录")
    return ("计划未变。补齐末批缺口后，未安排数与下界均为 3，可以确认最优。",)


def receipt_marginal_scene(policy, case):
    if case == "checkpoint-marginal-demo":
        return ("第 2、5 毫秒各有一个名额且已用完。等待者只能在第 2 毫秒重试，"
                "占用该名额的分片也能在第 5 毫秒重试。只给第 5 毫秒增加一个名额有用吗？",)
    marginal = policy.marginal_peak_slots
    if marginal is None:
        raise ValueError("需要 LAB-574")
    if case == "checkpoint-marginal-backward":
        slots = ((0, 1), (4, 1), (9, 1))
        jobs = ((1, 0, 1), (2, 0, 5), (3, 4, 10), (4, 9, 10))
        if marginal(slots, jobs, (0, 4, 9, None)) != (2, 1, 0):
            raise ValueError("原有分片既能推迟也能提前，时刻 0 有效")
        return ("给第 0 毫秒扩容时，可将分片 2、3 分别提前到 0、4，留出 9 给分片 4。",)
    verify = policy.verify_peak_schedule
    if verify is None:
        raise ValueError("需要 LAB-573")
    slots = ((2, 1), (5, 1), (8, 1), (11, 1))
    jobs = ((0, 2, 3), (1, 2, 6), (2, 5, 9), (3, 8, 9), (4, 11, 12))
    plan = (None, 2, 5, 8, 11)
    if verify(slots, jobs, plan, frozenset(), ((0, 3, 1),)) != "optimal":
        raise ValueError("请先确认原计划已达到容量限制下的最优值")
    if marginal(slots, jobs, plan) != (0, 1, 2, None):
        raise ValueError("检查从第 2 毫秒开始的换位路径及独立的末批")
    return ("前三批各自增加一个名额时，分别需移动 0、1、2 个原有分片。末批扩容无效。",)


def receipt_joint_scene(policy, case):
    if case == "checkpoint-joint-demo":
        return ("两个等待者只能在第 0 毫秒重试。该批唯一的占用者可以移到 4 或 8。"
                "若 4 和 8 各新增一个名额，能让几个等待者加入？",)
    joint = policy.joint_peak_slots
    if joint is None:
        raise ValueError("需要 LAB-575")
    jobs = ((1, 0, 9), (2, 4, 5), (3, 8, 9), (4, 0, 1), (5, 0, 1))
    old = (0, 4, 8, None, None)
    if case == "checkpoint-joint-reroute":
        slots = ((0, 2), (4, 1), (8, 1))
        plan = joint(slots, jobs + ((6, 0, 5),), old + (0,), (0, 1, 1))
        if plan != (8, 4, 8, 0, 0, 4):
            raise ValueError("分片 6 只能移到 4，分片 1 需要让出这个新增名额")
        return ("分片 1 改到 8，分片 6 改到 4。两个等待者都能在 0 重试。",)
    marginal = policy.marginal_peak_slots
    if marginal is None:
        raise ValueError("需要 LAB-574")
    slots = ((0, 1), (4, 1), (8, 1))
    if marginal(slots, jobs, old) != (0, 1, 1):
        raise ValueError("请核对两个后续批次单独扩容时的换位数")
    plan = joint(slots, jobs, old, (0, 1, 1))
    if plan not in tuple((t, 4, 8, *tail) for t in (4, 8) for tail in ((0, None), (None, 0))):
        raise ValueError("两次独立评估都依赖分片 1 让位，不能重复计算")
    return ("后两批单独扩容都能多安排一条。同时扩容仍只能多安排一条，因为分片 1 只能让位一次。",)


def receipt_rollout_scene(policy, case):
    if case == "checkpoint-rollout-demo":
        return ("两个满员批次各有一个名额，两个分片需要互换。"
                "若每次只允许移动一个分片，第一步的空位在哪里？",)
    rollout = policy.rollout_peak_slots
    if rollout is None:
        raise ValueError("需要 LAB-576")
    if case == "checkpoint-rollout-cycle":
        order = rollout(((0, 2), (4, 1)), (0, 8, 2), (None, 0, 4), (0, 4, 0))
        if order != (2, 8, 0):
            raise ValueError("先给分片 0 名额会卡住交换，请先让空位经过两个批次")
        return ("先移动 2，再移动 8，最后接纳 0。唯一的空位足以完成交换。",)
    joint = policy.joint_peak_slots
    if joint is None:
        raise ValueError("需要 LAB-575")
    slots = ((0, 1), (4, 1), (8, 1))
    jobs = ((1, 0, 5), (2, 4, 9), (3, 8, 9), (4, 0, 1))
    old, extra = (0, 4, 8, None), (0, 0, 1)
    target = joint(slots, jobs, old, extra)
    if target != (4, 8, 8, 0):
        raise ValueError("请核对末批扩容后的目标计划")
    expanded = tuple((t, cap + delta) for (t, cap), delta in zip(slots, extra))
    if rollout(expanded, tuple(j[0] for j in jobs), old, target) != (2, 1, 4):
        raise ValueError("应从末批新增空位开始，未换位的分片 3 不参与切换")
    return ("分片 2 先移到 8，分片 1 再移到 4，最后把分片 4 安排到 0。全程不超额。",)


def receipt_buffer_scene(policy, case):
    if case == "checkpoint-buffer-demo":
        return ("批次 0 与 4 要互换分片，4 与 8 也要互换，三批全部满员。"
                "如果只给 8 借一个名额，空位能否经过 4 到达 0 再返回？",)
    buffer = policy.buffer_peak_slots
    if buffer is None:
        raise ValueError("需要 LAB-577")
    if case == "checkpoint-buffer-isolated":
        slots = ((0, 1), (4, 1), (8, 1))
        if buffer(slots, (0, 4), (4, 0), {8: 1}) is not None:
            raise ValueError("批次 8 没有参与换位，无法把空位传给 0 或 4")
        return ("批次 8 虽有空位，但不能充当中转批次。现有借用范围内无法切换。",)
    rollout = policy.rollout_peak_slots
    if rollout is None:
        raise ValueError("需要 LAB-576")
    slots = ((0, 1), (4, 2), (8, 1))
    ids = (1, 2, 3, 4)
    old, target = (0, 4, 4, 8), (4, 0, 8, 4)
    if rollout(slots, ids, old, target) is not None:
        raise ValueError("满员时没有第一步可走")
    proposal = buffer(slots, old, target, {0: 5, 4: 9, 8: 2})
    if proposal != (2, (8,)):
        raise ValueError("共用批次 4 的两个环只需借一个名额")
    expanded = tuple((t, cap + int(t in proposal[1])) for t, cap in slots)
    if rollout(expanded, ids, old, target) != (3, 1, 2, 4):
        raise ValueError("请预演空位从 8 经 4、0、4 回到 8 的过程")
    return ("建议在批次 8 借一个名额，费用为 2。按 3、1、2、4 切换后，空位回到 8，可归还。",)


def receipt_return_scene(policy, case):
    if case == "checkpoint-return-demo":
        return ("两轮交换都需要批次 0 的临时名额。第一轮结束后名额空闲，"
                "若归还后不能再借，最早应在哪一轮结束时归还？",)
    release = policy.release_peak_slots
    if release is None:
        raise ValueError("需要 LAB-578")
    if case == "checkpoint-return-reuse":
        slots = ((0, 1, 1, 1), (4, 1, 1, 1))
        if release(slots, iter(((4, 0), (0, 4)) * 2)) != ((0, 4, 1), (4, 0, 1)):
            raise ValueError("批次 4 的借用量从未用到，批次 0 的空位还要复用")
        return ("开始前可归还批次 4 的名额。批次 0 在第 2 步暂时空闲，第 4 步才可归还。",)
    buffer, rollout = policy.buffer_peak_slots, policy.rollout_peak_slots
    if buffer is None or rollout is None:
        raise ValueError("需要 LAB-576 和 LAB-577")
    slots = ((0, 1), (4, 2), (8, 1))
    old, target = (0, 4, 4, 8), (4, 0, 8, 4)
    proposal = buffer(slots, old, target, {0: 5, 4: 9, 8: 2})
    if proposal != (2, (8,)):
        raise ValueError("请先核对临时名额的借用位置")
    state = tuple((t, cap, old.count(t), int(t in proposal[1])) for t, cap in slots)
    expanded = tuple((t, cap + extra) for t, cap, _, extra in state)
    order = rollout(expanded, (1, 2, 3, 4), old, target)
    if order != (3, 1, 2, 4):
        raise ValueError("请检查临时空位的转移顺序")
    moves = ((old[i - 1], target[i - 1]) for i in order)
    if release(state, moves) != ((4, 8, 1),):
        raise ValueError("第 4 步前批次 8 仍占用临时名额")
    return ("只借批次 8 的一个名额，完成第 4 步后即可永久归还。",)


def receipt_rollback_scene(policy, case):
    if case == "checkpoint-rollback-demo":
        return ("第 2 步后正向执行不再需要临时名额，但仍可退回第 1 步。"
                "第 1 步占用过这个名额，现在归还会影响哪次撤销？",)
    guard = policy.guard_peak_releases
    if guard is None:
        raise ValueError("需要 LAB-579")
    if case == "checkpoint-rollback-merge":
        rows = ((2, 8, 1), (3, 0, 1), (4, 8, 1))
        marks = ((2, 1), (5, 4), (6, 6))
        if guard(iter(rows), iter(marks)) != ((5, 0, 1), (5, 8, 2)):
            raise ValueError("第 5 步才确认到第 4 步，同批数量要合并并按时刻排序")
        return ("第 5 步可归还批次 0 的一个名额和批次 8 的两个名额。",)
    release = policy.release_peak_slots
    if release is None:
        raise ValueError("需要 LAB-578")
    slots = ((0, 1, 1, 1), (4, 1, 1, 1))
    moves = ((4, 0), (0, 4), (0, 4), (4, 0))
    forward = release(slots, iter(moves))
    if forward != ((2, 0, 1), (4, 4, 1)):
        raise ValueError("请先核对两个批次的正向归还时刻")
    marks = ((2, 1), (3, 2), (4, 4))
    if guard(iter(forward), iter(marks)) != ((3, 0, 1), (4, 4, 1)):
        raise ValueError("第 2 步仍可回滚到第 1 步，批次 0 需要多保留一步")
    return ("批次 0 的归还从第 2 步延至第 3 步，批次 4 仍在第 4 步归还。",)


def receipt_rent_scene(policy, case):
    if case == "checkpoint-rent-demo":
        return ("第 1 步可释放 4 个名额，第 3 步又有 3 个。第 8 步必须写检查点，"
                "此前只能写一次。选第 1 步或第 3 步，各要多占用多少名额步？",)
    plan = policy.plan_release_marks
    if plan is None:
        raise ValueError("需要 LAB-580")
    if case == "checkpoint-rent-tie":
        if plan(iter(((1, 2, 1), (3, 4, 1))), 5, 2) != (2, ((1, 1), (5, 5))):
            raise ValueError("两种方案都多占用 2 个名额步，平局时选字典序较小的方案")
        return ("第 1 步先写，第 3 步释放的名额等到第 5 步归还。",)
    guard = policy.guard_peak_releases
    if guard is None:
        raise ValueError("需要 LAB-579")
    rows = ((0, 0, 6), (1, 2, 4), (3, 2, 1), (3, 9, 2), (8, 9, 1))
    cost, marks = plan(iter(rows), 8, 2)
    if (cost, marks) != (8, ((3, 3), (8, 8))):
        raise ValueError("请比较第 1 步和第 3 步写入后所有批次的等待成本")
    if guard(iter(rows), iter(marks)) != ((0, 0, 6), (3, 2, 5), (3, 9, 2), (8, 9, 1)):
        raise ValueError("第 3 步确认后，批次 2 的两次归还应合并")
    return ("第 3 步写入后可归还 7 个名额，只有最早的 4 个多等两步，共 8 个名额步。",)


def receipt_blackout_scene(policy, case):
    if case == "checkpoint-blackout-demo":
        return ("第 5 步本应归还 4 个名额，第 6 步再归还 1 个。两次都失败，"
                "第 10 步才成功。第一批会多等 1 步还是 5 步？",)
    stress = policy.stress_release_marks
    if stress is None:
        raise ValueError("需要 LAB-581")
    if case == "checkpoint-blackout-pair":
        rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
        marks = ((2, 2), (5, 5), (6, 6), (10, 10))
        if stress(iter(rows), iter(marks), 2) != (24, 5, 10):
            raise ValueError("连续失败时，两批都要等到下一个成功检查点，扣除正常等待时间")
        return ("第 5、6 步连续失败最贵，第 10 步恢复，新增 24 个名额步。",)
    plan = policy.plan_release_marks
    if plan is None:
        raise ValueError("需要 LAB-580")
    rows = ((1, 2, 4), (3, 2, 1), (3, 9, 2), (8, 9, 1))
    cost, marks = plan(iter(rows), 8, 2)
    if (cost, marks) != (8, ((3, 3), (8, 8))):
        raise ValueError("请先核对正常写入时的最优计划")
    if stress(iter(rows), iter(marks), 1) != (35, 3, 8):
        raise ValueError("第 3 步失败后，7 个名额多等 5 步，原有等待不计入增量")
    return ("正常等待 8 个名额步，第 3 步失败新增 35 个，合计 43 个名额步。",)


def receipt_tolerance_scene(policy, case):
    if case == "checkpoint-tolerance-demo":
        return ("单次失败最多新增 6 个名额步，连续两次可能新增 12 或 24 个。"
                "预算为 6，能保证承受几次？哪条记录能推翻更高的承诺？",)
    tolerance = policy.release_tolerance
    if tolerance is None:
        raise ValueError("需要 LAB-582")
    rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    marks = ((2, 2), (5, 5), (6, 6), (10, 10))
    if case == "checkpoint-tolerance-boundary":
        if tolerance(iter(rows), iter(marks), 12) != (1, (24, 5, 10)):
            raise ValueError("第 2 步起连续两次失败恰好用完预算，继续检查后面的起点")
        return ("第 5 步起连续两次失败新增 24 个名额步，预算 12 只能保证一次。",)
    stress = policy.stress_release_marks
    if stress is None:
        raise ValueError("需要 LAB-581")
    k, witness = tolerance(iter(rows), iter(marks), 6)
    if (k, witness) != (1, (12, 2, 6)):
        raise ValueError("请返回最短超预算故障中起点最早的一段")
    if stress(iter(rows), iter(marks), k) != (6, 2, 5):
        raise ValueError("单次失败的最大损失应恰好等于预算")
    if stress(iter(rows), iter(marks), k + 1) != (24, 5, 10):
        raise ValueError("连续两次失败时，请核对损失最大的起点")
    return ("可保证一次。连续两次失败时，最早反例新增 12 个名额步，最坏情况新增 24 个。",)


def receipt_harden_scene(policy, case):
    if case == "checkpoint-harden-demo":
        return ("第 2、5 步一起失败会超预算，第 5、6 步一起失败也会超预算。"
                "单次失败都安全。只加固一次，选哪一步能同时阻断两段故障？",)
    harden = policy.harden_release_marks
    if harden is None:
        raise ValueError("需要 LAB-583")
    if case == "checkpoint-harden-empty":
        marks = ((1, 1), (3, 3), (5, 5), (7, 7))
        if harden(iter(((1, 0, 1),)), iter(marks), 4) != (5,):
            raise ValueError("空检查点也能接住积压的名额，次数相同时尽量推迟加固")
        return ("加固第 5 步，即使前两次都失败，名额也只多等 4 步。",)
    tolerance = policy.release_tolerance
    if tolerance is None:
        raise ValueError("需要 LAB-582")
    rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    marks = ((2, 2), (5, 5), (6, 6), (10, 10))
    if tolerance(iter(rows), iter(marks), 6) != (1, (12, 2, 6)):
        raise ValueError("先核对未加固时最短超预算故障的最早起点")
    if harden(iter(rows), iter(marks), 6) != (5,):
        raise ValueError("只阻断最早反例还不够，还要覆盖第 5、6 步连续失败的情况")
    return ("加固第 5 步后，单段故障只能发生在第 2 步或第 6 步，最多新增 6 个名额步。",)


def receipt_tariff_scene(policy, case):
    if case == "checkpoint-tariff-demo":
        return ("第 2、5 步和第 5、6 步这两段故障都要阻断。三个加固报价依次是 2、9、3。"
                "选中间一次或两端各一次，哪种方案更省钱？",)
    price = policy.price_release_barriers
    if price is None:
        raise ValueError("需要 LAB-584")
    rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    if case == "checkpoint-tariff-unavailable":
        offers = ((2, 2), (5, None), (6, 3), (10, 0))
        if price(iter(rows), iter(offers), 3) is not None:
            raise ValueError("第 5 步无法加固，仅它失败就会新增 4 个名额步")
        return ("预算只有 3 个名额步，第 5 步单独失败就会超预算，无可行方案。",)
    harden = policy.harden_release_marks
    if harden is None:
        raise ValueError("需要 LAB-583")
    offers = ((2, 2), (5, 9), (6, 3), (10, 0))
    if harden(iter(rows), ((t, t) for t, _ in offers), 6) != (5,):
        raise ValueError("先核对最少次数方案，哪一步能同时阻断两段故障？")
    if price(iter(rows), iter(offers), 6) != (5, (2, 6)):
        raise ValueError("请比较加固中间一步与加固两端的总费用")
    return ("只加固第 5 步要花 9，加固第 2、6 步合计花 5，节省 4。",)


def receipt_options_scene(policy, case):
    if case == "checkpoint-options-demo":
        return ("只加固第 5 步花 5，加固第 2、6 步也花 5。两种都安全。"
                "系统默认展示次数较少的方案，能据此断言最低费用方案唯一吗？",)
    count = policy.count_release_plans
    if count is None:
        raise ValueError("需要 LAB-585")
    rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    if case == "checkpoint-options-residue":
        offers = ((2, 0), (5, 0), (6, 0), (10, 0))
        if count(iter(rows), iter(offers), 6, 4) != (0, 1, False):
            raise ValueError("免费加固也会改变方案集合，余数为 1 不能证明唯一")
        return ("含第 5 步的方案有 4 种，另有两端一起加固的方案。共 5 种，模 4 余 1。",)
    price = policy.price_release_barriers
    if price is None:
        raise ValueError("需要 LAB-584")
    offers = ((2, 2), (5, 5), (6, 3), (10, 0))
    if price(iter(rows), iter(offers), 6) != (5, (5,)):
        raise ValueError("同价时先核对默认展示的最少次数方案")
    if count(iter(rows), iter(offers), 6, 2) != (5, 0, False):
        raise ValueError("同价但加固次数不同的方案也要计入，余数为 0 仍然有解")
    return ("默认只展示第 5 步，另选第 2、6 步也只花 5。两种方案模 2 余 0。",)


def receipt_essential_scene(policy, case):
    if case == "checkpoint-essential-demo":
        return ("最低费用方案只有两套，分别加固第 1、5 步和第 3、5 步。"
                "如果某个报价撤回，哪一步会让两套方案同时失效？",)
    classify = policy.classify_release_marks
    if classify is None:
        raise ValueError("需要 LAB-586")
    if case == "checkpoint-essential-free":
        offers = ((1, 0), (2, None), (3, 4), (4, 0))
        if classify(iter(((0, 1, 9),)), iter(offers), 0) != ((), (1,), (2, 3)):
            raise ValueError("第 1 步免费且可以省略，第 2 步无法加固，终点不分类")
        return ("名额在切换前就已归还。第 1 步可选，第 2、3 步都未入选。",)
    count = policy.count_release_plans
    if count is None:
        raise ValueError("需要 LAB-585")
    rows = ((1, 0, 1), (5, 0, 3))
    offers = ((1, 1), (3, 1), (5, 4), (6, 2), (9, 0))
    if count(iter(rows), iter(offers), 2, 2) != (5, 0, False):
        raise ValueError("先核对最低费用与方案数模 2 的余数")
    if classify(iter(rows), iter(offers), 2) != ((5,), (1, 3), (6,)):
        raise ValueError("第 5 步单独失败就会超预算，检查哪些步骤可以相互替代")
    return ("两套方案都必须加固第 5 步，第 1、3 步二选一，第 6 步未入选。",)


def receipt_withdraw_scene(policy, case):
    if case == "checkpoint-withdraw-demo":
        return ("原方案花 4 加固第 5 步。报价撤回后，改为加固第 2、6 步，分别花 2 和 3。"
                "新的总费用和相对原方案的增量各是多少？",)
    withdraw = policy.quote_withdrawals
    if withdraw is None:
        raise ValueError("需要 LAB-587")
    if case == "checkpoint-withdraw-split":
        rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1))
        offers = ((2, 2), (5, 4), (6, 3), (10, 0))
        if withdraw(iter(rows), iter(offers), 6) != (4, ((2, 0), (5, 1), (6, 0))):
            raise ValueError("每份报价独立撤回，第 5 步可以由两端共同替代，请报告增量")
        return ("第 5 步报价撤回后改为加固两端，总费用从 4 涨到 5，增量为 1。",)
    classify = policy.classify_release_marks
    if classify is None:
        raise ValueError("需要 LAB-586")
    rows = ((1, 0, 1), (5, 0, 3))
    offers = ((1, 1), (3, 7), (5, 4), (6, 2), (9, 0))
    if classify(iter(rows), iter(offers), 2) != ((1, 5), (), (3, 6)):
        raise ValueError("先核对原最低费用方案中的两个必选点")
    if withdraw(iter(rows), iter(offers), 2) != (5, ((1, 6), (3, 0), (5, None), (6, 0))):
        raise ValueError("第 1 步可由第 3 步替代，第 5 步单独失败就会超预算")
    return ("第 1、5 步都是必选点。撤回前者多花 6，撤回后者无解。",)


def receipt_bundle_scene(policy, case):
    if case == "checkpoint-bundle-demo":
        return ("第 1、3、5 步任选一个加固就够，报价分别是 2、2、9。"
                "单独撤回前两份中的任一份都不涨价，同时撤回会怎样？",)
    build = policy.withdraw_quote_ranges
    if build is None:
        raise ValueError("需要 LAB-588")
    rows = ((1, 0, 1),)
    offers = ((1, 2), (3, 2), (5, 9), (7, 0))
    base, query = build(iter(rows), iter(offers), 4)
    if base != 2:
        raise ValueError("原方案只需加固一个报价为 2 的检查点")
    if case == "checkpoint-bundle-repeat":
        if (query(1, 3), query(0, 7), query(1, 3)) != (7, None, 7):
            raise ValueError("撤回全部报价后再次查询原区间，结果应保持不变")
        return ("撤回全部报价会无解，两次查询第 1 至 3 步都只增加 7。",)
    withdraw = policy.quote_withdrawals
    if withdraw is None:
        raise ValueError("需要 LAB-587")
    singles = withdraw(iter(rows), iter(offers), 4)
    if singles != (base, ((1, 0), (3, 0), (5, 0))):
        raise ValueError("每份报价单独撤回时都还有同价方案")
    if any(query(t, t) != delta for t, delta in singles[1]) or query(1, 3) != 7:
        raise ValueError("单点查询应与逐份撤回一致，两份同时撤回时不能直接相加")
    return ("两份同价报价单独撤回都不涨价，一起撤回却要多花 7。",)


def receipt_frontier_scene(policy, case):
    if case == "checkpoint-frontier-demo":
        return ("三个报价单独撤回都安全，撤回相邻两份都会超预算。"
                "两段风险共享中间报价，合并后还能看出哪些撤回是多余的吗？",)
    scan = policy.critical_quote_ranges
    if scan is None:
        raise ValueError("需要 LAB-589")
    steps = (2, 5, 6)
    if case == "checkpoint-frontier-overlap":
        def query(lo, hi):
            return sum(lo <= t <= hi for t in steps)

        if scan(iter(steps), query, 1) != ((2, 5, 2), (5, 6, 2)):
            raise ValueError("两段极小风险区间可以共享第 5 步，不能合并")
        return ("第 2 至 5 步和第 5 至 6 步分别超预算，删掉任一端就安全。",)
    build = policy.withdraw_quote_ranges
    if build is None:
        raise ValueError("需要 LAB-588")
    rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1))
    offers = ((2, 2), (5, 5), (6, 3), (10, 0))
    base, query = build(iter(rows), iter(offers), 6)
    if base != 5:
        raise ValueError("请核对撤回前的最低费用")
    if scan(iter(steps), query, 0) != ((2, 5, None), (5, 6, None)):
        raise ValueError("单份撤回仍有同价方案，撤回相邻两份才会无解")
    return ("两段极小风险区间都包含第 5 步，分别撤回任一整段都会无解。",)


def receipt_omission_scene(policy, case):
    if case == "checkpoint-omission-demo":
        return ("报价步骤是 2、5、6、9，报告只列出 [2,5] 和 [6,9]。"
                "两条增量都正确，还需要检查哪个跨越两段边界的相邻组合？",)
    verify = policy.verify_quote_frontier
    if verify is None:
        raise ValueError("需要 LAB-590")
    steps = (2, 5, 6, 9)

    def query(lo, hi):
        return sum(lo <= t <= hi for t in steps)

    if case == "checkpoint-omission-middle":
        partial = ((2, 5, 2), (6, 9, 2))
        if verify(iter(steps), query, 1, iter(partial)) is not False:
            raise ValueError("两条增量都正确，但遗漏了跨边界的 [5,6]")
        return ("核验拒绝了漏报 [5,6] 的清单。",)
    scan = policy.critical_quote_ranges
    if scan is None:
        raise ValueError("需要 LAB-589")
    report = scan(iter(steps), query, 1)
    if report != ((2, 5, 2), (5, 6, 2), (6, 9, 2)):
        raise ValueError("先核对扫描器的三段极小风险区间")
    if verify(iter(steps), query, 1, iter(report)) is not True:
        raise ValueError("完整清单应通过核验")
    if verify(iter(steps), query, 1, iter(report[1:])) is not False:
        raise ValueError("删除首条后必须识别前缀漏报")
    return ("三条报告全部通过，删除首条后核验发现前缀漏报。",)


def receipt_witness_scene(policy, case):
    if case == "checkpoint-witness-demo":
        return ("清单中有 [1,8] 和 [3,10] 两段风险。用户追问 [2,9] 时，"
                "两条都与它重叠，哪条能证明这次撤回有风险？",)
    index = policy.index_quote_risks
    if index is None:
        raise ValueError("需要 LAB-591")
    if case == "checkpoint-witness-overlap":
        report = ((1, 8, 7), (3, 10, 9), (8, 11, 9))
        lookup = index(iter(report))
        if lookup(2, 9) != (0, None):
            raise ValueError("部分重叠不能证明整条风险记录被包含")
        if lookup(1, 11) != (3, report[1]):
            raise ValueError("同为 9 的两条证据，选左端较早的那条")
        return ("[2,9] 安全。[1,11] 包含三条证据，最低费用至少增加 9。",)
    verify = policy.verify_quote_frontier
    if verify is None:
        raise ValueError("需要 LAB-590")
    steps = (2, 5, 6, 9)
    report = ((2, 5, 2), (5, 6, 2), (9, 9, None))

    def query(lo, hi):
        return None if hi == 9 else sum(lo <= t <= hi for t in steps)

    if verify(iter(steps), query, 1, iter(report)) is not True:
        raise ValueError("清单未通过核验，不能建立索引")
    lookup = index(iter(report))
    if lookup(2, 9) != (3, report[2]) or lookup(2, 6) != (2, report[0]):
        raise ValueError("优先引用无解证据，只有有限增量时保留原始区间")
    return ("第 9 步单独撤回已无解。[2,6] 的证据只能保证至少增加 2。",)


def receipt_recap_scene(policy, case):
    if case == "checkpoint-recap-demo":
        return ("第 2、5 步一起撤回会涨价 7。用户将上限调到 7，"
                "若还要撤回第 9 步，现有证据能保证费用仍在上限内吗？",)
    build = policy.reassess_quote_risk
    if build is None:
        raise ValueError("需要 LAB-592")
    steps = (2, 5, 9, 12)
    if case == "checkpoint-recap-gap":
        def lookup(a, b):
            if (a, b) != (2, 5):
                raise ValueError("请先定位实际撤回的首末报价步骤")
            return 1, (2, 5, 7)

        assess = build(iter(steps), 4, lookup)
        if assess(3, 4, 0) != "safe" or assess(1, 8, 7) != "safe":
            raise ValueError("空集合增量为零，精确增量等于上限也安全")
        return ("[3,4] 没有报价，[1,8] 恰好撤回第 2、5 步，增量为 7。",)
    index = policy.index_quote_risks
    if index is None:
        raise ValueError("需要 LAB-591")
    lookup = index(iter(((2, 5, 7), (12, 12, None))))
    assess = build(iter(steps), 4, lookup)
    if (assess(2, 9, 6), assess(2, 9, 7), assess(2, 12, 99)) != ("risk", "unknown", "impossible"):
        raise ValueError("区分有限下界、证据不足和已证实无解")
    return ("[2,9] 至少涨价 7，上限为 6 时有风险，上限为 7 时仍待确认。含第 12 步则无解。",)


def receipt_bisect_scene(policy, case):
    if case == "checkpoint-bisect-demo":
        return ("五个逐步扩大的撤回范围都待确认。只够查一次，若中间一段恰好达到上限，"
                "哪些更小的范围也能确认安全？",)
    probe = policy.probe_quote_chain
    if probe is None:
        raise ValueError("需要 LAB-593")
    if case == "checkpoint-bisect-partial":
        spans = ((2, 2), (2, 5), (2, 9), (2, 11), (2, 12))
        calls = []

        def query(lo, hi):
            calls.append((lo, hi))
            return {2: 1, 5: 3, 9: 7, 11: 8, 12: None}[hi]

        result = probe(iter(spans), 7, 1, lambda *_: "unknown", query)
        if calls != [(2, 9)] or result != ("safe", "safe", "safe", "unknown", "unknown"):
            raise ValueError("只能补查中间一段，达到上限仍安全，更大范围保持未知")
        return ("一次补查确认前三段安全，后两段仍待确认。",)
    build = policy.reassess_quote_risk
    if build is None:
        raise ValueError("需要 LAB-592")

    def lookup(lo, hi):
        return (2, (12, 12, None)) if hi == 12 else (1, (2, 5, 7))

    assess = build(iter((2, 5, 9, 11, 12)), 4, lookup)
    spans = ((2, 5), (2, 9), (2, 11), (2, 12))
    calls = []

    def exact(lo, hi):
        calls.append((lo, hi))
        return {5: 7, 9: 8, 11: 10, 12: None}[hi]

    result = probe(iter(spans), 7, 1, assess, exact)
    if calls != [(2, 9)] or result != ("safe", "risk", "risk", "risk"):
        raise ValueError("先排除已知首尾，只查两个未知区间中靠前的一段")
    return ("旧证据确认首尾，补查 [2,9] 得到增量 8，后续更大范围都有风险。",)


def receipt_reprobe_scene(policy, case):
    if case == "checkpoint-reprobe-demo":
        return ("预算 3 次，先后收到下标 2、4 的结果，随后下标 2 的相同回执又到一次。"
                "重启后还剩几次查询？",)
    resume = policy.resume_quote_chain
    if resume is None:
        raise ValueError("需要 LAB-594")
    if case == "checkpoint-reprobe-conflict":
        try:
            resume(6, 7, 3, iter(((2, 7), (4, 6))))
        except ValueError:
            return ("两次都安全，但范围扩大后增量从 7 降至 6，拒绝恢复。",)
        raise ValueError("两次都安全也要核对增量是否单调")
    probe = policy.probe_quote_chain
    if probe is None:
        raise ValueError("需要 LAB-593")
    spans = tuple((1, end) for end in range(1, 7))
    journal = []

    def query(lo, hi):
        i = spans.index((lo, hi))
        value = (1, 3, 7, 8, None, None)[i]
        journal.append((i, value))
        return value

    states = probe(iter(spans), 7, 2, lambda *_: "unknown", query)
    if journal != [(2, 7), (4, None)] or states != ("safe",) * 3 + ("unknown", "risk", "risk"):
        raise ValueError("先核对中断前两次查询的下标与状态")
    journal.append(journal[0])
    if resume(len(spans), 7, 3, iter(journal)) != (states, 1, 3):
        raise ValueError("重复回执不扣预算，恢复后应继续查下标 3")
    return ("三条回执对应两次查询，恢复后剩一次，下一步查下标 3。",)


def receipt_inflight_scene(policy, case):
    if case == "checkpoint-inflight-demo":
        return ("进程重启时只看到补查意图，状态查询也超时了。"
                "能断言请求从未受理吗？预留的那次预算现在能给别人用吗？",)
    reconcile = policy.reconcile_quote_intent
    if reconcile is None:
        raise ValueError("需要 LAB-595")
    intent = ("job-7", 4)
    rows = ((2, 7),)
    if case == "checkpoint-inflight-unknown":
        def prior(log):
            return ("safe",) * 3 + ("unknown",) * 3, 2, 4

        result = reconcile(intent, iter(rows), prior, lambda *_: ("unknown", None))
        if result != ("wait", 1, None):
            raise ValueError("状态未知时等待，保留一次预算，不能直接重发")
        return ("尚不能确认请求是否受理，保留一次预算，另有一次可用。",)
    replay = policy.resume_quote_chain
    if replay is None:
        raise ValueError("需要 LAB-594")
    checks = []

    def resume(log):
        return replay(6, 7, 3, iter(log))

    def inspect(token, i):
        checks.append((token, i))
        return "done", None

    result = reconcile(intent, iter(rows), resume, inspect)
    if result != ("append", 1, (4, None)):
        raise ValueError("完成且无解也要追加回执")
    again = reconcile(intent, iter((*rows, result[2])), resume, inspect)
    if again != ("clear", 1, None) or checks != [intent]:
        raise ValueError("本地已有回执，只清理意图，不能重复对账或扣费")
    return ("首次恢复补入无解回执，再次恢复只清理意图，仍剩一次预算。",)


def receipt_cas_scene(policy, case):
    if case == "checkpoint-cas-demo":
        return ("版本 8 的日志缺少回执，准备追加时版本已变成 11。"
                "幂等键没变，能直接拿新版本号提交旧建议吗？",)
    commit = policy.commit_quote_recovery
    if commit is None:
        raise ValueError("需要 LAB-596")
    key = ("job-7", 4)
    before = ((2, 7),)
    after = (*before, (4, None))
    writes = []

    def cas(*args):
        writes.append(args)
        return len(writes) == 2

    if case == "checkpoint-cas-replaced":
        reads = iter(((8, key, before), (9, ("job-8", 4), before)))
        result = commit(key, 2, reads.__next__, lambda *_: ("retry", 1, None), cas)
        if result != "retired" or writes != [(8, key, "retry", None)]:
            raise ValueError("下标相同但幂等键已变，旧任务应退出")
        return ("版本 9 已属于新任务，旧任务没有再次申请重试。",)
    reconcile = policy.reconcile_quote_intent
    if reconcile is None:
        raise ValueError("需要 LAB-595")
    reads = iter(((8, key, before), (11, key, after)))

    def resume(rows):
        if rows == before:
            return ("safe",) * 3 + ("unknown",) * 3, 2, 4
        if rows == after:
            return ("safe",) * 3 + ("unknown", "risk", "risk"), 1, 3
        raise ValueError("回执重复或内容异常")

    def decide(intent, journal):
        return reconcile(intent, iter(journal), resume, lambda *_: ("done", None))

    result = commit(key, 2, reads.__next__, decide, cas)
    if result != "clear" or writes != [(8, key, "append", (4, None)), (11, key, "clear", None)]:
        raise ValueError("版本冲突后要重新对账，回执已存在时只清理意图")
    return ("版本 8 的追加未提交，版本 11 已有回执，只清理意图。",)


def receipt_ambiguous_scene(policy, case):
    if case == "checkpoint-ambiguous-demo":
        return ("版本 8 的提交超时，审计只返回从版本 9 到 10 的成功记录。"
                "能据此判断是谁把版本 8 改到了 9 吗？",)
    resolve = policy.resolve_quote_commit
    if resolve is None:
        raise ValueError("需要 LAB-597")
    key = ("job-7", 4)
    attempt = ("a", 8, key, "append", (4, None))
    if case == "checkpoint-ambiguous-peer":
        peer = ("b", *attempt[1:])
        if resolve(attempt, iter((peer, peer))) != "rejected":
            raise ValueError("动作相同但尝试号不同，版本 8 已被另一方占用")
        return ("尝试 b 完成相同动作，尝试 a 未提交。",)
    commit = policy.commit_quote_recovery
    if commit is None:
        raise ValueError("需要 LAB-596")
    audit = []

    def cas(version, intent, action, receipt):
        audit.append(("a", version, intent, action, receipt))
        raise TimeoutError("提交成功后响应丢失")

    try:
        commit(key, 2, lambda: (8, key, ((2, 7),)), lambda *_: ("append", 1, (4, None)), cas)
    except TimeoutError:
        if audit != [attempt]:
            raise ValueError("写入超时后不能直接重发")
    else:
        raise ValueError("提交超时应交给上层查证")
    if resolve(attempt, iter(())) != "unknown":
        raise ValueError("空审计不能证明写入失败")
    if resolve(attempt, iter(audit)) != "committed":
        raise ValueError("审计补齐后应识别本次提交")
    return ("响应超时后先保留未知，审计补齐后确认成功，全程只写入一次。",)


def receipt_corroborate_scene(policy, case):
    if case == "checkpoint-corroborate-demo":
        return ("来源 x 和 y 对版本 8 的提交者说法不同，y 和 z 又在版本 9 上冲突。"
                "若最多一个来源不可靠，排除谁才能同时解释两处矛盾？",)
    corroborate = policy.corroborate_quote_audit
    if corroborate is None:
        raise ValueError("需要 LAB-598")
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    b = ("b", *a[1:])
    c = ("c", 9, ("job-8", 3), "retry", None)
    d = ("d", *c[1:])
    if case == "checkpoint-corroborate-duplicate":
        if corroborate(iter((("x", a), ("x", a), ("x", c), ("z", c)))) != (c,):
            raise ValueError("同一来源重复投递不能算两份独立证据")
        return ("只有版本 9 的提交得到两个来源支持。",)
    resolve = policy.resolve_quote_commit
    if resolve is None:
        raise ValueError("需要 LAB-597")
    reports = (("x", a), ("y", b), ("z", c))
    for rows, expected, verdict in ((reports, (c,), "unknown"),
                                    ((*reports, ("y", d)), (a, c), "committed")):
        audit = corroborate(iter(rows))
        if audit != expected or resolve(a, iter(audit)) != verdict:
            raise ValueError("按同一来源解释所有冲突，再用共同证据查证尝试 a")
    return ("起初尝试 a 的结果未知，版本 9 的冲突排除了来源 y，现可确认 a 已提交。",)


def receipt_consensus_scene(policy, case):
    if case == "checkpoint-consensus-demo":
        return ("尝试 a 要提交版本 8。两个来源分别称 b 和 c 赢得版本 8。"
                "最多一个来源不可靠，能否判断 a 的结果？",)
    infer = policy.infer_quote_outcome
    if infer is None:
        raise ValueError("需要 LAB-599")
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    if case == "checkpoint-consensus-minority":
        d = ("d", 9, ("job-8", 3), "retry", None)
        reports = (("x", a), ("x", a), ("z", d))
        if infer(a, iter(reports)) != ("unknown", (2, 0, 1)):
            raise ValueError("排除 x 后缺少版本 8 的证据，不能按多数解释认定成功")
        return ("两种解释支持成功，一种证据不足，提交结果仍未知。",)
    corroborate = policy.corroborate_quote_audit
    if corroborate is None:
        raise ValueError("需要 LAB-598")
    reports = (("x", ("b", *a[1:])), ("y", ("c", *a[1:])))
    if corroborate(iter(reports)) != ():
        raise ValueError("两个来源指向不同赢家，没有共同的成功记录")
    if infer(a, iter(reports)) != ("rejected", (0, 2, 0)):
        raise ValueError("两种解释都排除了 a，不能仅凭记录交集为空就返回未知")
    return ("无法确认赢家是 b 还是 c，但两种解释都证明 a 未提交。",)


def receipt_brief_scene(policy, case):
    if case == "checkpoint-brief-demo":
        return ("两行独立来源的记录能证明提交成功，另三行也能证明同一结论。"
                "如果先删掉短证明中的关键行，最后留下的引用一定最少吗？",)
    explain = policy.explain_quote_outcome
    if explain is None:
        raise ValueError("需要 LAB-600")
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    if case == "checkpoint-brief-unknown":
        rows = (("x", a), ("y", ("b", *a[1:])))
        calls = []

        def uncertain(target, stream):
            calls.append((target, tuple(stream)))
            return "unknown", (1, 1, 0)

        if explain(a, iter(rows), uncertain) != ("unknown", None) or calls != [(a, rows)]:
            raise ValueError("全量结论未知时停止，不再挑选子集")
        return ("完整审计无法确定提交结果，保留未知。",)
    infer = policy.infer_quote_outcome
    if infer is None:
        raise ValueError("需要 LAB-599")
    c = ("c", 9, ("job-8", 3), "retry", None)
    rows = (("x", a), ("y", c), ("z", ("d", *c[1:])), ("w", a))
    if explain(a, iter(rows), infer) != ("committed", (0, 3)):
        raise ValueError("第 0、3 行已能独立证明成功，三行证明仍可缩短")
    return ("提交已确认。只引用第 0、3 行，无需展示其他任务的回执。",)


def receipt_rebind_scene(policy, case):
    if case == "checkpoint-rebind-demo":
        return ("旧报告引用来源 x 的第二条相同记录。重新排序后，x 的记录位于第 1、4 行，"
                "第 0 行来自 y，业务内容相同。应引用哪一行？",)
    rebind = policy.rebind_quote_citations
    if rebind is None:
        raise ValueError("需要 LAB-601")
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    x, y, z = ("x", a), ("y", a), ("z", a)
    rows = (x, x, y, z)
    if case == "checkpoint-rebind-drift":
        if rebind(iter(rows), iter((x, y, y, z)), (0, 2)) is not None:
            raise ValueError("来源集合没变，但各来源的投递次数已变，不能复用旧报告")
        return ("引用行仍存在，来源 x 少一条、y 多一条，需要重新核验。",)
    explain = policy.explain_quote_outcome
    if explain is None:
        raise ValueError("需要 LAB-600")

    def infer(target, stream):
        sources = {source for source, record in stream if record == target}
        if len(sources) >= 2:
            return "committed", (len(sources) + 1, 0, 0)
        return "unknown", (len(sources), 0, 1)

    verdict, ids = explain(a, iter(rows), infer)
    if (verdict, ids) != ("committed", (0, 2)):
        raise ValueError("旧报告应选择最早的两个独立来源")
    if rebind(iter(rows), iter((z, y, x, x)), ids) != ((0, 2), (2, 1)):
        raise ValueError("保留旧报告的来源和引用顺序，不能改选新导出的前两行")
    return ("旧报告第 0、2 行分别对应新导出的第 2、1 行，来源仍是 x 和 y。",)


def receipt_pages_scene(policy, case):
    if case == "checkpoint-pages-demo":
        return ("引用位于第 0、2、3 页，允许两次请求，每次最多三页。"
                "若第一次读第 0 至 2 页，会多读哪一页？",)
    plan = policy.plan_citation_pages
    if plan is None:
        raise ValueError("需要 LAB-602")
    if case == "checkpoint-pages-blocked":
        mapping = ((0, 4), (1, 0), (2, 2))
        if plan(iter(mapping), 1, 3, 2, iter((3,))) != (4, ((0, 2), (4, 4))):
            raise ValueError("第 3 页禁读，检查请求内部经过的每一页")
        return ("合并第 0 至 2 页，单独读第 4 页，避开禁读页。",)
    rebind = policy.rebind_quote_citations
    if rebind is None:
        raise ValueError("需要 LAB-601")
    rows = tuple((src, ("a", 8, ("job-7", 4), "append", (4, None))) for src in "abcdefgh")
    exported = tuple(rows[i] for i in (1, 3, 4, 5, 2, 6, 0, 7))
    mapping = rebind(iter(rows), iter(exported), (0, 1, 2))
    if mapping != ((0, 6), (1, 0), (2, 4)):
        raise ValueError("先核对重排后的三个新行号")
    if plan(iter(mapping), 2, 3, 2, iter(())) != (3, ((0, 0), (2, 3))):
        raise ValueError("按新行号所在页规划，单独读第 0 页就能跳过第 1 页")
    return ("两次请求共读三页，覆盖新行号 6、0、4，跳过无关的第 1 页。",)


def receipt_preflight_scene(policy, case):
    if case == "checkpoint-preflight-demo":
        return ("计划先读第 0 页，再读第 2 至 4 页。执行前第 3 页被禁读。"
                "若整份计划必须通过校验，第一批还能发出吗？",)
    dispatch = policy.dispatch_citation_pages
    if dispatch is None:
        raise ValueError("需要 LAB-603")
    rows = ((0, 8), (1, 0), (2, 4))
    calls = []

    def fetch(lo, hi):
        calls.append((lo, hi))
        return f"ticket-{lo}"

    if case == "checkpoint-preflight-denied":
        plan = (4, ((0, 0), (2, 4)))
        try:
            dispatch(iter(rows), 2, 3, 2, 4, iter((3,)), plan, fetch)
        except ValueError:
            if calls:
                raise ValueError("整份计划通过前不能发出第一批请求")
            return ("第二批跨过禁读页，整份计划被拒绝，读取次数为零。",)
        raise ValueError("必须拒绝跨过第 3 页的请求")
    planner = policy.plan_citation_pages
    if planner is None:
        raise ValueError("需要 LAB-602")
    plan = planner(iter(rows), 2, 3, 2, iter(()))
    if plan != (4, ((0, 0), (2, 4))):
        raise ValueError("请核对分页计划的总页数和平局顺序")
    tickets = dispatch(iter(rows), 2, 3, 2, 4, iter((1,)), plan, fetch)
    if tickets != ("ticket-0", "ticket-2") or calls != [(0, 0), (2, 4)]:
        raise ValueError("通过校验后按计划顺序读取，每批一次")
    return ("计划避开禁读的第 1 页，两批共四页，按顺序取得两张票。",)


def receipt_pagegap_scene(policy, case):
    if case == "checkpoint-pagegap-demo":
        return ("请求第 0、2、3、4 页，回执依次来自第 4、0、2、4 页。"
                "四条回执是否足够？还缺哪一页？",)
    collect = policy.collect_citation_pages
    if collect is None:
        raise ValueError("需要 LAB-604")
    if case == "checkpoint-pagegap-stale":
        events = (("a", "s", 0, "p0"), ("a", "old", 0, "p0"))
        try:
            collect(((0, 0),), ("a",), "s", iter(events))
        except ValueError:
            return ("收齐后仍检查尾部，拒绝了旧快照回执。",)
        raise ValueError("页号和引用相同也必须核对快照")
    dispatch = policy.dispatch_citation_pages
    if dispatch is None:
        raise ValueError("需要 LAB-603")
    spans = ((0, 0), (2, 4))
    rows = ((0, 8), (1, 0), (2, 4))
    tickets = dispatch(iter(rows), 2, 3, 2, 4, iter((1,)), (4, spans), lambda a, b: f"t{a}")
    if tickets != ("t0", "t2"):
        raise ValueError("先核对两批请求的票号和顺序")
    events = (("t2", "s", 4, "p4"), ("t0", "s", 0, "p0"), ("t2", "s", 2, "p2"))
    result = collect(spans, tickets, "s", iter((*events, events[0])))
    if result != (((0, "p0"), (2, "p2"), (4, "p4")), (("t2", 3, 3),)):
        raise ValueError("第 4 页的重复回执不能补上第 3 页")
    return ("四条回执只覆盖三页，票号 t2 仍缺第 3 页。",)


def receipt_impact_scene(policy, case):
    if case == "checkpoint-impact-demo":
        return ("每页两行，引用在新行号 0、4、5、8。第 1 至 3 页尚未收到。"
                "要定位全部引用，最少还需补读哪几页？",)
    trace = policy.trace_citation_gaps
    if trace is None:
        raise ValueError("需要 LAB-605")
    rows = ((0, 8), (1, 5), (2, 0), (3, 4))
    if case == "checkpoint-impact-shared":
        result = trace(iter(rows), 2, iter(((0, "p"), (4, "p"))), iter((("t", 1, 3),)))
        if result != (((0, 4, 0, "p"), (2, 0, 0, "p")), (("t", 2, (1, 3)),)):
            raise ValueError("同页引用合并补读，已收页即使引用相同也要保留页号")
        return ("只需补第 2 页，同时解锁旧行号 1、3。",)
    collect = policy.collect_citation_pages
    if collect is None:
        raise ValueError("需要 LAB-604")
    events = (("t", "s", 4, "p4"), ("t", "s", 0, "p0"))
    pages, gaps = collect(((0, 4),), ("t",), "s", iter(events))
    if (pages, gaps) != (((0, "p0"), (4, "p4")), (("t", 1, 3),)):
        raise ValueError("核对第 0、4 页之间的完整缺口")
    ready, pending = trace(iter(rows), 2, iter(pages), iter(gaps))
    if ready != ((0, 4, 0, "p4"), (2, 0, 0, "p0")) or pending != (("t", 2, (1, 3)),):
        raise ValueError("缺三页，但只有第 2 页包含待定位的引用")
    return ("票号 t 仍缺三页，只有第 2 页阻塞引用，另外两页无需补读。",)


def receipt_unlock_scene(policy, case):
    if case == "checkpoint-unlock-demo":
        return ("第 1 页能单独凑齐权重 6 的材料，第 4、8 页一起才能凑齐权重 10 的材料。"
                "预算两页，先选单页收益最高的页面会怎样？",)
    plan = policy.prioritize_citation_pages
    if plan is None:
        raise ValueError("需要 LAB-606")
    if case == "checkpoint-unlock-pair":
        pages = (("a", 1, (0,)), ("a", 4, (1,)), ("b", 8, (2,)))
        claims = ((6, (0,)), (10, (1, 2)))
        if plan(iter(pages), iter(claims), 2) != (10, (4, 8), (1,)):
            raise ValueError("只有全部依赖就绪才计分，请比较两页组合的收益")
        return ("选择第 4、8 页，能凑齐权重 10 的核验材料。",)
    trace = policy.trace_citation_gaps
    if trace is None:
        raise ValueError("需要 LAB-605")
    rows = ((0, 2), (1, 8), (2, 16), (3, 3), (4, 0))
    ready, pending = trace(iter(rows), 2, iter(((0, "p0"),)), iter((("a", 1, 4), ("b", 8, 8))))
    if ready != ((4, 0, 0, "p0"),) or pending != (("a", 1, (0, 3)), ("a", 4, (1,)), ("b", 8, (2,))):
        raise ValueError("先核对旧行号 4 的就绪状态和三页待补引用")
    claims = ((6, (0, 3)), (10, (1, 2)), (2, (4,)), (3, (1, 2, 4)))
    if plan(iter(pending), iter(claims), 2) != (15, (4, 8), (1, 2, 3)):
        raise ValueError("同一页可以支持多条结论，别漏掉已经就绪的材料")
    return ("补读第 4、8 页后预计有三条结论可核验，总权重 15。",)


def receipt_resilient_scene(policy, case):
    if case == "checkpoint-resilient-demo":
        return ("第 1、4 页共用票号 a，第 8 页使用票号 b。只能选两页，"
                "若选第 1、4 页，票号 a 故障后还能收到几页？",)
    hedge = policy.hedge_citation_pages
    if hedge is None:
        raise ValueError("需要 LAB-607")
    pages = (("a", 1, (0, 3)), ("a", 4, (1,)), ("b", 8, (2,)))
    if case == "checkpoint-resilient-shared":
        claims = ((4, (0,)), (4, (1,)), (4, (2,)))
        if hedge(iter(pages), iter(claims), 2) != (4, 8, (1, 8), "a"):
            raise ValueError("同票号的页面会一起失败，平局时分别核对页号和票号")
        return ("分开选择第 1、8 页，任一票号故障仍能保住 4 分。",)
    plan = policy.prioritize_citation_pages
    if plan is None:
        raise ValueError("需要 LAB-606")
    claims = ((6, (0, 3)), (5, (1,)), (4, (2,)), (10, (0, 1)), (2, (9,)))
    if plan(iter(pages), iter(claims), 2) != (23, (1, 4), (0, 1, 3, 4)):
        raise ValueError("先核对全成功时共用票号 a 的两页收益")
    if hedge(iter(pages), iter(claims), 2) != (6, 12, (1, 8), "a"):
        raise ValueError("票号 a 故障时，第 8 页和原本就绪的材料都要计分")
    return ("选第 1、4 页全成功得 23 分，保底 2 分。改选第 1、8 页全成功得 12 分，保底 6 分。",)


def receipt_guarantee_scene(policy, case):
    if case == "checkpoint-guarantee-demo":
        return ("两条结论各值 4 分，分别只依赖票号 a、b。任一票号失败还能保住 4 分。"
                "能提前指定哪一条结论一定有材料吗？",)
    guarantee = policy.guarantee_citation_claims
    if guarantee is None:
        raise ValueError("需要 LAB-608")
    if case == "checkpoint-guarantee-alternatives":
        pages = (("a", 1, (0,)), ("b", 4, (1,)), ("c", 8, (2,)))
        claims = (((0, 1), (1, 2), (0, 2)), ((0, 1), (1, 2)))
        result = guarantee(iter(pages), (1, 4, 8), iter(claims))
        if result != (("guaranteed", None), ("conditional", "b")):
            raise ValueError("逐组检查备用证据，只有第二条结论的所有组都依赖 b")
        return ("第一条总能换用另一组证据，第二条会被票号 b 的故障阻断。",)
    hedge = policy.hedge_citation_pages
    if hedge is None:
        raise ValueError("需要 LAB-607")
    pages = (("a", 1, (0,)), ("a", 4, (1,)), ("b", 8, (2,)))
    claims = ((4, (0,)), (4, (1,)), (4, (2,)))
    plan = hedge(iter(pages), iter(claims), 2)
    if plan != (4, 8, (1, 8), "a"):
        raise ValueError("先核对单票故障下的保底选页方案")
    result = guarantee(iter(pages), plan[2], ((ids,) for _, ids in claims))
    if result != (("conditional", "a"), ("blocked", None), ("conditional", "b")):
        raise ValueError("保底 4 分并不能保证某一条指定结论始终可核验")
    return ("保底 4 分，但没有固定一条结论始终可核验。第 4 页未选，第二条材料始终不齐。",)


def receipt_faultset_scene(policy, case):
    if case == "checkpoint-faultset-demo":
        return ("核验数据库连接诊断有三套材料，分别需要 ab、bc、ac 两张票。"
                "逐张停用都能核验，同时停用哪两张会阻断全部路径？",)
    cut = policy.minimum_ticket_cut
    if cut is None:
        raise ValueError("需要 LAB-609")
    if case == "checkpoint-faultset-greedy":
        pages = (("a", 1, (0, 1, 2, 3)), ("b", 4, (4, 5, 6)), ("c", 8, (7, 8, 9)))
        options = ((0, 4), (1, 5), (2, 7), (3, 8), (6,), (9,))
        if cut(iter(pages), (1, 4, 8), iter(options)) != ("b", "c"):
            raise ValueError("检查最后两条路径各自唯一的依赖，再判断是否还需要 a")
        return ("a 影响四组，但单独依赖 b、c 的两组迫使我们选中这两张票，已覆盖全部六组。",)
    guarantee = policy.guarantee_citation_claims
    if guarantee is None:
        raise ValueError("需要 LAB-608")
    pages = (("c", 8, (2,)), ("a", 1, (0,)), ("b", 4, (1,)))
    selected = (1, 4, 8)
    options = ((0, 1), (1, 2), (0, 2))
    if guarantee(iter(pages), selected, iter((options,))) != (("guaranteed", None),):
        raise ValueError("单票故障时仍有一组齐备")
    if cut(iter(pages), selected, iter(options)) != ("a", "b"):
        raise ValueError("任意两票都能阻断，检查字典序")
    return ("单票故障仍能核验。a、b 同时失败后，只剩 c，三组材料都不齐。",)


def receipt_claimdeps_scene(policy, case):
    if case == "checkpoint-claimdeps-demo":
        return ("数据库连接超时的日志已就绪，但报告还引用了同一时段的网络探测。"
                "若探测记录只靠票号 n 取回，n 失效会影响哪些结论？",)
    propagate = policy.propagate_claim_cuts
    if propagate is None:
        raise ValueError("需要 LAB-610")
    if case == "checkpoint-claimdeps-cycle":
        try:
            propagate(iter(((None, (1,)), (None, (0,)))))
        except ValueError:
            return ("两条结论互为依据，即使自身材料全部就绪，也要拒绝循环论证。",)
        raise ValueError("必须拒绝互相引用的结论")
    cut = policy.minimum_ticket_cut
    if cut is None:
        raise ValueError("需要 LAB-609")
    pages = (("n", 1, (0,)), ("n", 4, (1,)))
    probe = cut(iter(pages), (1, 4), iter(((0,), (1,))))
    if probe != ("n",):
        raise ValueError("两份网络探测记录共用票号 n")
    claims = ((None, (1, 2)), (probe, ()), (("d", "e"), ()), (None, ()))
    if propagate(iter(claims)) != ((probe, 1), (probe, 1), (("d", "e"), 2), None):
        raise ValueError("沿前置关系追溯到探测结论 1，保留独立观察")
    return ("票号 n 失效会阻断网络探测及依赖它的综合诊断，独立的超时日志仍可核验。",)


def receipt_claimscope_scene(policy, case):
    if case == "checkpoint-claimscope-demo":
        return ("综合诊断依赖网络探测和超时日志。探测仅靠票号 n，日志已就绪。"
                "若要求能承受任一票号失效，分别请求综合诊断和日志，能留下哪些内容？",)
    scope = policy.scope_claim_report
    if scope is None:
        raise ValueError("需要 LAB-611")
    if case == "checkpoint-claimscope-remap":
        deps = ((), (4, 3), (3,), (), ())
        risks = (None, None, ((), 2), None, None)
        result = scope(deps, iter(risks), iter((2, 1, 2)), 0)
        if result != (((1, (2, 1)), (3, ()), (4, ())), ((2, 2),)):
            raise ValueError("保留引用顺序，拒绝记录只写一次旧编号")
        return ("旧行 1 引用的 4、3 改为 2、1。拒绝记录中的 2 仍指旧行 2。",)
    propagate = policy.propagate_claim_cuts
    if propagate is None:
        raise ValueError("需要 LAB-610")
    claims = ((None, (1, 2)), (("n",), ()), (None, (3,)), (None, ()))
    risks = propagate(iter(claims))
    probe = (("n",), 1)
    if risks != (probe, probe, None, None):
        raise ValueError("综合诊断受探测票号 n 影响")
    deps = tuple(refs for _, refs in claims)
    if scope(deps, iter(risks), iter((0, 2)), 1) != (((2, (1,)), (3, ())), ((0, 1),)):
        raise ValueError("应保留独立请求的日志及其前置，指出综合诊断被探测阻断")
    return ("综合诊断暂缓，原始来源是探测结论 1。报告只保留超时日志及其时间依据。",)


def receipt_claimdiff_scene(policy, case):
    if case == "checkpoint-claimdiff-demo":
        return ("两版报告的诊断都引用第 1 行（从 0 编号）。旧版第 1 行是探测 4，"
                "新版是探测 5。只比较行号会漏掉什么？",)
    diff = policy.diff_claim_reports
    if diff is None:
        raise ValueError("需要 LAB-612")
    if case == "checkpoint-claimdiff-replace":
        old = ((2, (1,)), (4, ()), (8, (0,)), (9, (0, 2)))
        new = ((2, (1,)), (5, ()), (8, (0,)), (9, (0, 2)))
        if diff(iter(old), iter(new)) != ((5,), (4,), (2,), (8, 9)):
            raise ValueError("探测替换直接影响 2，沿两条路径抵达 9 也只记录一次")
        return ("结论 2 改用了探测 5，结论 8、9 需要间接复核。",)
    scope = policy.scope_claim_report
    if scope is None:
        raise ValueError("需要 LAB-611")
    deps = ((), (2,), ())
    risks = ((("n",), 0), None, None)
    old = scope(deps, iter(risks), iter((0, 1)), 0)
    new = scope(deps, iter(risks), iter((0, 1)), 1)
    if old != (((0, ()), (1, (2,)), (2, ())), ()) or new != (((1, (1,)), (2, ())), ((0, 0),)):
        raise ValueError("提高容错要求后只应移除观察 0 并重排引用")
    if diff(iter(old[0]), iter(new[0])) != ((), (0,), (), ()):
        raise ValueError("两版结论 1 引用的原始编号都是 2")
    return ("移除观察 0 后，结论 1 的前置行号从 2 变成 1，仍指向同一份日志。",)


def receipt_claimwaves_scene(policy, case):
    if case == "checkpoint-claimwaves-demo":
        return ("两个复核名额，只有探测 5 已就绪。诊断 2 依赖探测 5，结果在批末确认。"
                "首批的第二个名额能分给诊断 2 吗？",)
    plan = policy.plan_claim_waves
    if plan is None:
        raise ValueError("需要 LAB-613")
    if case == "checkpoint-claimwaves-barrier":
        rows = ((2, (1,)), (5, ()), (7, ()), (9, ()), (11, ()))
        changes = ((2, 5, 7, 9, 11), (), (), ())
        if plan(iter(rows), changes, 2) != ((5, 7), (2, 9), (11,)):
            raise ValueError("首批不能提前使用探测 5，次批要让诊断 2 与积压任务重新排序")
        return ("首批复核 5、7，次批新就绪的 2 优先于 9、11，最后单独复核 11。",)
    diff = policy.diff_claim_reports
    if diff is None:
        raise ValueError("需要 LAB-612")
    old = ((2, (1, 2)), (4, ()), (6, ()), (8, (0,)), (9, (0,)))
    new = ((2, (1, 2)), (5, ()), (6, ()), (8, (0,)), (9, (0,)))
    changes = diff(iter(old), iter(new))
    if changes != ((5,), (4,), (2,), (8, 9)):
        raise ValueError("检查探测替换和间接受影响的两条结论")
    if plan(iter(new), changes, 2) != ((5,), (2,), (8, 9)):
        raise ValueError("沿用日志 6，依次确认探测 5、诊断 2，再并行复核 8 和 9")
    return ("日志 6 沿用已有结果。先复核新探测 5，再复核诊断 2，第三批并行复核 8、9。",)


def receipt_claimrun_scene(policy, case):
    if case == "checkpoint-claimrun-demo":
        return ("探测 5 未通过，日志 7 通过。诊断 2 只依赖探测，观察 9 只依赖日志。"
                "第二批应送审哪些编号？若收到两条日志回执却没有探测回执呢？",)
    run = policy.run_claim_waves
    if run is None:
        raise ValueError("需要 LAB-614")
    rows = ((2, (1,)), (5, ()), (7, ()), (9, (2,)))
    calls = []
    duplicate = case == "checkpoint-claimrun-duplicate"

    def review(ids):
        calls.append(ids)
        if duplicate:
            return iter(((7, True), (7, True)))
        return ((i, i != 5) for i in reversed(ids))

    if duplicate:
        try:
            run(iter(rows), ((5, 7), (2, 9)), review)
        except ValueError:
            if calls == [(5, 7)]:
                return ("两条回执都属于日志 7，探测 5 的结果缺失，已停止后续送审。",)
        raise ValueError("重复回执必须在首批报错并停止")
    plan = policy.plan_claim_waves
    if plan is None:
        raise ValueError("需要 LAB-613")
    waves = plan(iter(rows), ((2, 5, 7, 9), (), (), ()), 2)
    if waves != ((5, 7), (2, 9)):
        raise ValueError("先规划两批复核任务")
    result = run(iter(rows), waves, review)
    if calls != [(5, 7), (9,)] or result != (
            (5, "failed"), (7, "passed"), (2, "skipped"), (9, "passed")):
        raise ValueError("跳过诊断 2，继续送审独立观察 9，并按计划顺序记录结果")
    return ("探测 5 未通过，诊断 2 跳过。日志 7 通过，第二批只送审观察 9。",)


def receipt_claimwhy_scene(policy, case):
    if case == "checkpoint-claimwhy-demo":
        return ("探测 5 未通过，引用它的观察 8、9 都被跳过。综合诊断依赖这两条观察。"
                "报告中应列出几个实际送审未通过的编号？",)
    explain = policy.explain_skipped_claims
    if explain is None:
        raise ValueError("需要 LAB-615")
    if case == "checkpoint-claimwhy-merge":
        rows = ((2, (3, 4)), (5, ()), (7, ()), (8, (1, 5)), (9, (1, 2)), (11, ()))
        results = ((11, "failed"), (5, "failed"), (7, "failed"),
                   (8, "skipped"), (9, "skipped"), (2, "skipped"))
        if explain(iter(rows), iter(results)) != ((8, (5, 11)), (9, (5, 7)), (2, (5, 7))):
            raise ValueError("合并两条分支时先去重，共享的探测 5 只占一个名额")
        return ("诊断 2 受 5、7、11 阻断，报告只列 5、7，表示至少两个不同失败点。",)
    run = policy.run_claim_waves
    if run is None:
        raise ValueError("需要 LAB-614")
    rows = ((2, (2, 3)), (5, ()), (8, (1,)), (9, (1,)))
    results = run(iter(rows), ((5,), (8, 9), (2,)), lambda ids: ((i, False) for i in ids))
    if results != ((5, "failed"), (8, "skipped"), (9, "skipped"), (2, "skipped")):
        raise ValueError("探测 5 未通过，三个依赖项均应跳过")
    if explain(iter(rows), iter(results)) != ((8, (5,)), (9, (5,)), (2, (5,))):
        raise ValueError("两条路径都指向同一个失败点")
    return ("观察 8、9 和诊断 2 均未送审。唯一未通过复核的是探测 5。",)


def receipt_claimresume_scene(policy, case):
    if case == "checkpoint-claimresume-demo":
        return ("探测 5 补审通过，观察 8、9 现在都可送审。诊断 2 依赖两条观察。"
                "若只收到观察 8 的两份相同通过回执，诊断 2 可以送审吗？",)
    resume = policy.resume_claim_reviews
    if resume is None:
        raise ValueError("需要 LAB-616")
    if case == "checkpoint-claimresume-replay":
        rows = ((2, (2, 3)), (5, ()), (8, (1,)), (9, (1,)))
        states = ((5, "failed"), (8, "skipped"), (9, "skipped"), (2, "skipped"))
        released = resume(iter(rows), iter(states), iter((5, 8, 8, 9)))
        if released != ((8, 9), (), (), (2,)):
            raise ValueError("重复的 8 不能代替观察 9 的通过回执")
        return ("探测 5 通过后只释放观察 8、9，直到 9 也通过才释放诊断 2。",)
    explain = policy.explain_skipped_claims
    if explain is None:
        raise ValueError("需要 LAB-615")
    rows = ((2, (1, 2, 3)), (5, ()), (7, ()), (11, ()))
    states = ((5, "failed"), (7, "failed"), (11, "failed"), (2, "skipped"))
    if explain(iter(rows), iter(states)) != ((2, (5, 7)),):
        raise ValueError("报告只展示最小的两个失败编号")
    if resume(iter(rows), iter(states), iter((5, 7, 11))) != ((), (), (2,)):
        raise ValueError("样本未列出 11，仍须等待它通过")
    return ("报告只列 5、7，完整前置还包括 11。第三份通过回执到达后，诊断 2 才可送审。",)


def receipt_claimstate_scene(policy, case):
    if case == "checkpoint-claimstate-demo":
        return ("第 1 条回执让观察 9 可以送审，第 2 条是重复回执，第 3 条才确认观察 9。"
                "第 2 条到达时存档的报告能写观察 9 已通过吗？",)
    query = policy.query_claim_state
    if query is None:
        raise ValueError("需要 LAB-617")
    states = ((5, "failed"), (9, "skipped"), (2, "skipped"))
    events = (5, 5, 9)
    if case == "checkpoint-claimstate-skew":
        try:
            query(iter(states), iter(events), iter(((9,), ())), iter(((1, 9),)))
        except ValueError:
            return ("末条回执缺少对应的送审名单，即使只查早期状态也拒绝这份记录。",)
        raise ValueError("不能静默截断较长的回执流")
    resume = policy.resume_claim_reviews
    if resume is None:
        raise ValueError("需要 LAB-616")
    rows = ((2, (2,)), (5, ()), (9, (1,)))
    released = resume(iter(rows), iter(states), iter(events))
    if released != ((9,), (), (2,)):
        raise ValueError("重复回执占一个时点，送审名单为空")
    queries = ((3, 9), (2, 9), (0, 9), (3, 2))
    if query(iter(states), iter(events), iter(released), iter(queries)) != (
            "passed", "ready", "skipped", "ready"):
        raise ValueError("观察 9 到第三条才通过，诊断 2 此时仅可送审")
    return ("观察 9 在时点 2 仍待送审确认，时点 3 已通过。诊断 2 刚具备送审条件。",)


def receipt_claimwindow_scene(policy, case):
    if case == "checkpoint-claimwindow-demo":
        return ("探测 5 在时点 1 通过，观察 9 同时变为可送审。"
                "报告写着探测未通过、观察可送审，这两行能来自同一时点吗？",)
    find = policy.find_claim_window
    if find is None:
        raise ValueError("需要 LAB-618")
    if case == "checkpoint-claimwindow-mixed":
        history = {5: ("failed", "passed", "passed"), 9: ("skipped", "ready", "passed")}
        report = ((5, "failed"), (9, "ready"))
        if find(2, iter(report), lambda t, i: history[i][t]) is not None:
            raise ValueError("两行各自成立的时点没有交集")
        return ("探测仅在时点 0 未通过，观察仅在时点 1 可送审，报告混用了两个时点。",)
    query = policy.query_claim_state
    if query is None:
        raise ValueError("需要 LAB-617")
    states = ((5, "failed"), (9, "skipped"))

    def lookup(t, i):
        return query(iter(states), iter((5, 5, 9)), iter(((9,), (), ())), iter(((t, i),)))[0]

    if find(3, iter(((5, "passed"), (9, "ready"))), lookup) != (1, 2):
        raise ValueError("重复回执未改变状态，两个相邻时点都应保留")
    return ("时点 1 和 2 都符合报告。仅凭这两行无法确定具体归档时点。",)


def receipt_claimclash_scene(policy, case):
    if case == "checkpoint-claimclash-demo":
        return ("第 0 行只在时点 0 成立，第 1 行只在时点 1 成立，第 2 行从未成立。"
                "若只需证明报告存在矛盾，最少要引用哪几行？",)
    locate = policy.locate_claim_clash
    if locate is None:
        raise ValueError("需要 LAB-619")
    if case == "checkpoint-claimclash-order":
        windows = ((2, 6), (0, 2), (6, 7), (8, 9))
        if locate(iter(windows)) != (0, 3):
            raise ValueError("先发现的 (1, 2) 仍须与后来的 (0, 3) 比较")
        return ("第 0 行与第 1、2 行分别在端点相交，与第 3 行冲突。选取 (0, 3)。",)
    find = policy.find_claim_window
    if find is None:
        raise ValueError("需要 LAB-618")
    history = {5: ("failed", "passed", "passed"), 9: ("skipped", "ready", "passed")}
    report = ((5, "failed"), (9, "ready"), (9, "failed"))
    windows = tuple(find(2, iter((row,)), lambda t, i: history[i][t]) for row in report)
    if windows != ((0, 0), (1, 1), None):
        raise ValueError("逐行核对观察 9 是否曾处于 failed 状态")
    if locate(iter(windows)) != (2,):
        raise ValueError("从未成立的单行优先于冲突行对")
    return ("第 2 行称观察 9 未通过，但历史中它从跳过变为可送审再通过。仅此一行就足以指出矛盾。",)


def receipt_claimrepair_scene(policy, case):
    if case == "checkpoint-claimrepair-demo":
        return ("时点 0 需复核一条探测，费用 5。时点 1 需复核两条同源日志，"
                "整批费用 3。若按来源计费，哪个时点更省？",)
    plan = policy.plan_claim_recheck
    if plan is None:
        raise ValueError("需要 LAB-620")
    costs = {"log": 3, "probe": 5}
    if case == "checkpoint-claimrepair-shared":
        rows = (("log", (0, 0)), ("log", (0, 0)), ("probe", (1, 1)))
        if plan(1, iter(rows), costs) != (3, 1, (0, 1)):
            raise ValueError("两条日志只产生一次费用，但两行都要列出")
        return ("选时点 1，复核第 0、1 行日志，合计费用 3。",)
    locate = policy.locate_claim_clash
    if locate is None:
        raise ValueError("需要 LAB-619")
    rows = (("log", None), ("probe", (2, 4)), ("log", (4, 6)), ("log", (0, 1)))
    if locate(window for _, window in rows) != (0,):
        raise ValueError("第 0 行自身就能证明报告有矛盾")
    if plan(6, iter(rows), costs) != (3, 4, (0, 3)):
        raise ValueError("日志必须复核，保留探测的同时还要尽量减少待复核行数")
    return ("第 0 行足以证明矛盾。选时点 4，复核第 0、3 行，共用一次日志读取。",)


def receipt_claimgate_scene(policy, case):
    if case == "checkpoint-claimgate-demo":
        return ("只允许复核日志第 0 行，但归档按页返回，第一页还包含未授权的第 1 行。"
                "读取后只展示第 0 行能满足读取权限吗？",)
    screen = policy.screen_claim_pages
    if screen is None:
        raise ValueError("需要 LAB-621")
    costs = {"log": 3, "probe": 5}
    if case == "checkpoint-claimgate-neighbor":
        rows = (("log", 1, None), ("log", 1, (0, 1)))
        try:
            screen(1, iter(rows), (3, 0, (0,)), costs, 3, frozenset({0}))
        except ValueError:
            return ("第 1 行虽无需复核，整页读取仍会越权。请求已在读取前被拒绝。",)
        raise ValueError("同页存在未授权行，必须拒绝整份计划")
    plan = policy.plan_claim_recheck
    if plan is None:
        raise ValueError("需要 LAB-620")
    rows = (("log", 4, None), ("probe", 4, (1, 2)), ("log", 7, (0, 0)), ("log", 4, (1, 2)))
    proposal = plan(2, ((source, window) for source, _, window in rows), costs)
    if proposal != (3, 1, (0, 2)):
        raise ValueError("时点 1 只需复核两行日志")
    requests = screen(2, iter(rows), proposal, costs, 3, frozenset({0, 2, 3}))
    if requests != (("log", 4, (0,)), ("log", 7, (2,))):
        raise ValueError("两页日志共享来源费用，探测的同号页不在请求范围内")
    return ("预算 3 恰好覆盖日志来源。请求第 4、7 页，只复核第 0、2 行。",)


def receipt_claimread_scene(policy, case):
    if case == "checkpoint-claimread-demo":
        return ("日志预检锁定版本 7。第 4 页返回版本 7，第 7 页返回版本 8。"
                "即使行号都匹配，能把两页一起交给报告吗？",)
    fetch = policy.read_claim_pages
    if fetch is None:
        raise ValueError("需要 LAB-622")
    versions = {"log": 7}
    manifest = {("log", 4): frozenset({0, 1}), ("log", 7): frozenset({2})}
    calls = []
    drift = case == "checkpoint-claimread-drift"

    def read(source, page, version):
        calls.append((source, page, version))
        if page == 4:
            return "log", 4, 7, iter(((1, "ready"), (0, "passed")))
        return "log", 7, 8 if drift else 7, iter(((2, "failed"),))

    expected = [("log", 4, 7), ("log", 7, 7)]
    if drift:
        try:
            fetch(iter((("log", 4, (0,)), ("log", 7, (2,)))), versions, manifest, read)
        except ValueError:
            if calls == expected:
                return ("第 7 页版本变化，整批拒绝，第 4 页结果也不交付。",)
        raise ValueError("必须按锁定版本读取并拒绝混合版本")
    screen = policy.screen_claim_pages
    if screen is None:
        raise ValueError("需要 LAB-621")
    rows = (("log", 4, None), ("log", 4, (0, 1)), ("log", 7, None))
    requests = screen(1, iter(rows), (3, 0, (0, 2)), {"log": 3}, 3, frozenset({0, 1, 2}))
    if requests != (("log", 4, (0,)), ("log", 7, (2,))):
        raise ValueError("第 1 行无需复核")
    result = fetch(iter(requests), versions, manifest, read)
    if calls != expected or result != ((0, "passed"), (2, "failed")):
        raise ValueError("核对两页完整内容后只返回目标行")
    return ("两页都来自版本 7。第 0 行通过，第 2 行未通过，同页的第 1 行不输出。",)


def receipt_claimmerge_scene(policy, case):
    if case == "checkpoint-claimmerge-demo":
        return ("诊断 9 只依赖探测 5。两页上的探测都已从未通过改为通过，"
                "诊断仍写着因前置受阻而跳过。这份报告还缺哪项复核？",)
    merge = policy.merge_claim_states
    if merge is None:
        raise ValueError("需要 LAB-623")
    report = ((5, "failed"), (9, "skipped"), (5, "failed"))
    deps = {9: (5,), 5: ()}
    if case == "checkpoint-claimmerge-stale":
        try:
            merge(iter(report), deps, (0, 2), iter(((0, "passed"), (2, "passed"))))
        except ValueError:
            return ("探测已通过，诊断的跳过原因不再成立。保留原报告，等待核对诊断状态。",)
        raise ValueError("未更新的诊断也要检查，不能推定它已通过")
    fetch = policy.read_claim_pages
    if fetch is None:
        raise ValueError("需要 LAB-622")
    requests = (("log", 4, (0, 2)), ("log", 7, (1,)))
    pages = {4: ((2, "passed"), (0, "passed")), 7: ((1, "ready"),)}
    manifest = {("log", 4): frozenset({0, 2}), ("log", 7): frozenset({1})}
    updates = fetch(iter(requests), {"log": 7}, manifest,
                    lambda s, p, v: (s, p, v, iter(pages[p])))
    if updates != ((0, "passed"), (2, "passed"), (1, "ready")):
        raise ValueError("按页面请求顺序交付三行")
    if merge(iter(report), deps, (0, 1, 2), iter(updates)) != ((5, "passed"), (9, "ready")):
        raise ValueError("按行号合并后再按结论去重，诊断仍待送审")
    return ("三行归并为两条结论。探测 5 已通过，诊断 9 仅具备送审条件。",)


def receipt_claimproof_scene(policy, case):
    if case == "checkpoint-claimproof-demo":
        return ("探测 5 通过和探测 7 撤销通过在同一批提交。此前只有 7 通过。"
                "如果逐行回放时短暂看到两项通过，能据此确认报告吗？",)
    replay = policy.replay_claim_history
    if replay is None:
        raise ValueError("需要 LAB-624")
    start = {5: "failed", 7: "passed"}
    swap = ((5, "failed", "passed"), (7, "passed", "failed"))
    if case == "checkpoint-claimproof-atomic":
        report = ((5, "passed"), (7, "passed"))
        if replay(start, iter(report), iter((iter(swap),))) != ():
            raise ValueError("批内短暂同时通过，提交前后均不成立")
        return ("两项同时通过只出现在批内，不能作为已提交的报告依据。",)
    merge = policy.merge_claim_states
    if merge is None:
        raise ValueError("需要 LAB-623")
    report = merge(iter(start.items()), {5: (), 7: ()}, (0,), iter(((0, "passed"),)))
    if report != ((5, "passed"), (7, "passed")):
        raise ValueError("两项探测独立，合并后均为通过")
    batches = (swap, ((7, "failed", "passed"),), (), ((5, "passed", "failed"),),
               ((5, "failed", "passed"),))
    if replay(start, iter(report), (iter(batch) for batch in batches)) != ((2, 3), (5, 5)):
        raise ValueError("空批延续匹配，撤销通过会断开区间")
    return ("两项探测在时点 2、3、5 同时通过。时点 4 撤销过一次，不能合成连续区间。",)


def receipt_claimfresh_scene(policy, case):
    if case == "checkpoint-claimfresh-demo":
        return ("报告从时点 0 到 6 始终匹配。探测在 0、4 各采样一次，每次有效 3 个时点。"
                "截至 6，能证明最近 4 个时点都有有效探测吗？",)
    check = policy.check_claim_freshness
    if check is None:
        raise ValueError("需要 LAB-625")
    if case == "checkpoint-claimfresh-gap":
        samples = ((0, "probe"), (4, "probe"))
        if check(6, iter(((0, 6),)), {"probe": 3}, iter(samples), 4) != ("warming", 4):
            raise ValueError("时点 3 缺少有效探测，连续覆盖要重新计数")
        return ("探测在时点 3 过期，恢复后仅连续覆盖 4、5、6，尚未达到四个时点。",)
    replay = policy.replay_claim_history
    if replay is None:
        raise ValueError("需要 LAB-624")
    batches = ((), ((5, "passed", "failed"),), ((5, "failed", "passed"),), (), ())
    matches = replay({5: "passed"}, iter(((5, "passed"),)), (iter(b) for b in batches))
    if matches != ((0, 1), (3, 5)):
        raise ValueError("时点 2 撤销通过，时点 3 恢复")
    samples = ((0, "log"), (0, "probe"), (2, "probe"), (4, "probe"))
    if check(5, iter(matches), {"log": 6, "probe": 2}, iter(samples), 3) != ("current", 3):
        raise ValueError("两路证据没有过期，报告从时点 3 重新连续匹配")
    return ("日志和探测持续有效，报告在时点 3 恢复匹配，到时点 5 恰好满足连续三次的要求。",)


def receipt_claimfinal_scene(policy, case):
    if case == "checkpoint-claimfinal-demo":
        return ("工单要求查明数据库连接失败原因，禁止重启。两条超时记录来自同一份日志，"
                "连接池指标仍待复核。能把连接池耗尽写成有两个来源支持的解释吗？",)
    decide = policy.decide_diagnosis
    if decide is None:
        raise ValueError("需要 LAB-626")
    facts = ((5, "log", "support"), (7, "metrics", "support"))
    visible = frozenset({5, 7})
    if case == "checkpoint-claimfinal-restricted":
        states = ((5, "passed"), (7, "passed"), (9, "passed"))
        evidence = facts + ((9, "trace", "oppose"),)
        if decide(("current", 1), iter(states), iter(evidence), visible) != ("restricted", ()):
            raise ValueError("不可披露的证据会影响裁决，暂缓报告且不输出编号")
        return ("证据披露受限，暂缓诊断，不列引用，不执行重启。",)
    merge = policy.merge_claim_states
    replay = policy.replay_claim_history
    check = policy.check_claim_freshness
    if merge is None or replay is None or check is None:
        raise ValueError("联练需要 LAB-623 至 LAB-626")
    initial = {5: "passed", 7: "failed"}
    states = merge(iter(initial.items()), {5: (), 7: ()}, (1,), iter(((1, "passed"),)))
    if states != ((5, "passed"), (7, "passed")):
        raise ValueError("先按行号合并指标复核结果")
    batches = (((7, "failed", "passed"),), (), ())
    matches = replay(initial, iter(states), (iter(b) for b in batches))
    if matches != ((1, 3),):
        raise ValueError("从第一次提交起，两项复核结果才同时匹配")
    samples = ((0, "log"), (1, "metrics"), (3, "metrics"))
    freshness = check(3, iter(matches), {"log": 4, "metrics": 2}, iter(samples), 3)
    if freshness != ("current", 1):
        raise ValueError("核对两路证据与历史匹配区间是否连续覆盖三个时点")
    verdict, refs = decide(freshness, iter(states), iter(facts), visible)
    if (verdict, refs) != ("supported", (5, 7)):
        raise ValueError("需要两个已通过且可披露的独立来源")
    return (f"只读诊断：日志显示等待连接超时［{refs[0]}］，指标显示连接池已满［{refs[1]}］。"
            "两项证据支持连接池耗尽，尚不能排除其他原因。未执行重启。",)


def play(policy, case):
    if case.startswith("checkpoint-claimfinal-"):
        return receipt_claimfinal_scene(policy, case)
    if case.startswith("checkpoint-claimfresh-"):
        return receipt_claimfresh_scene(policy, case)
    if case.startswith("checkpoint-claimproof-"):
        return receipt_claimproof_scene(policy, case)
    if case.startswith("checkpoint-claimmerge-"):
        return receipt_claimmerge_scene(policy, case)
    if case.startswith("checkpoint-claimread-"):
        return receipt_claimread_scene(policy, case)
    if case.startswith("checkpoint-claimgate-"):
        return receipt_claimgate_scene(policy, case)
    if case.startswith("checkpoint-claimrepair-"):
        return receipt_claimrepair_scene(policy, case)
    if case.startswith("checkpoint-claimclash-"):
        return receipt_claimclash_scene(policy, case)
    if case.startswith("checkpoint-claimwindow-"):
        return receipt_claimwindow_scene(policy, case)
    if case.startswith("checkpoint-claimstate-"):
        return receipt_claimstate_scene(policy, case)
    if case.startswith("checkpoint-claimresume-"):
        return receipt_claimresume_scene(policy, case)
    if case.startswith("checkpoint-claimwhy-"):
        return receipt_claimwhy_scene(policy, case)
    if case.startswith("checkpoint-claimrun-"):
        return receipt_claimrun_scene(policy, case)
    if case.startswith("checkpoint-claimwaves-"):
        return receipt_claimwaves_scene(policy, case)
    if case.startswith("checkpoint-claimdiff-"):
        return receipt_claimdiff_scene(policy, case)
    if case.startswith("checkpoint-claimscope-"):
        return receipt_claimscope_scene(policy, case)
    if case.startswith("checkpoint-claimdeps-"):
        return receipt_claimdeps_scene(policy, case)
    if case.startswith("checkpoint-faultset-"):
        return receipt_faultset_scene(policy, case)
    if case.startswith("checkpoint-guarantee-"):
        return receipt_guarantee_scene(policy, case)
    if case.startswith("checkpoint-resilient-"):
        return receipt_resilient_scene(policy, case)
    if case.startswith("checkpoint-unlock-"):
        return receipt_unlock_scene(policy, case)
    if case.startswith("checkpoint-impact-"):
        return receipt_impact_scene(policy, case)
    if case.startswith("checkpoint-pagegap-"):
        return receipt_pagegap_scene(policy, case)
    if case.startswith("checkpoint-preflight-"):
        return receipt_preflight_scene(policy, case)
    if case.startswith("checkpoint-pages-"):
        return receipt_pages_scene(policy, case)
    if case.startswith("checkpoint-rebind-"):
        return receipt_rebind_scene(policy, case)
    if case.startswith("checkpoint-brief-"):
        return receipt_brief_scene(policy, case)
    if case.startswith("checkpoint-consensus-"):
        return receipt_consensus_scene(policy, case)
    if case.startswith("checkpoint-corroborate-"):
        return receipt_corroborate_scene(policy, case)
    if case.startswith("checkpoint-ambiguous-"):
        return receipt_ambiguous_scene(policy, case)
    if case.startswith("checkpoint-cas-"):
        return receipt_cas_scene(policy, case)
    if case.startswith("checkpoint-inflight-"):
        return receipt_inflight_scene(policy, case)
    if case.startswith("checkpoint-reprobe-"):
        return receipt_reprobe_scene(policy, case)
    if case.startswith("checkpoint-bisect-"):
        return receipt_bisect_scene(policy, case)
    if case.startswith("checkpoint-recap-"):
        return receipt_recap_scene(policy, case)
    if case.startswith("checkpoint-witness-"):
        return receipt_witness_scene(policy, case)
    if case.startswith("checkpoint-omission-"):
        return receipt_omission_scene(policy, case)
    if case.startswith("checkpoint-frontier-"):
        return receipt_frontier_scene(policy, case)
    if case.startswith("checkpoint-bundle-"):
        return receipt_bundle_scene(policy, case)
    if case.startswith("checkpoint-withdraw-"):
        return receipt_withdraw_scene(policy, case)
    if case.startswith("checkpoint-essential-"):
        return receipt_essential_scene(policy, case)
    if case.startswith("checkpoint-options-"):
        return receipt_options_scene(policy, case)
    if case.startswith("checkpoint-tariff-"):
        return receipt_tariff_scene(policy, case)
    if case.startswith("checkpoint-harden-"):
        return receipt_harden_scene(policy, case)
    if case.startswith("checkpoint-tolerance-"):
        return receipt_tolerance_scene(policy, case)
    if case.startswith("checkpoint-blackout-"):
        return receipt_blackout_scene(policy, case)
    if case.startswith("checkpoint-rent-"):
        return receipt_rent_scene(policy, case)
    if case.startswith("checkpoint-rollback-"):
        return receipt_rollback_scene(policy, case)
    if case.startswith("checkpoint-return-"):
        return receipt_return_scene(policy, case)
    if case.startswith("checkpoint-buffer-"):
        return receipt_buffer_scene(policy, case)
    if case.startswith("checkpoint-rollout-"):
        return receipt_rollout_scene(policy, case)
    if case.startswith("checkpoint-joint-"):
        return receipt_joint_scene(policy, case)
    if case.startswith("checkpoint-marginal-"):
        return receipt_marginal_scene(policy, case)
    if case.startswith("checkpoint-certify-"):
        return receipt_certify_scene(policy, case)
    if case.startswith("checkpoint-deficit-"):
        return receipt_deficit_scene(policy, case)
    if case.startswith("checkpoint-overload-"):
        return receipt_overload_scene(policy, case)
    if case.startswith("checkpoint-deadline-"):
        return receipt_deadline_scene(policy, case)
    if case.startswith("checkpoint-burst-"):
        return receipt_burst_scene(policy, case)
    if case.startswith("checkpoint-forecast-"):
        return receipt_forecast_scene(policy, case)
    if case.startswith("checkpoint-amplify-"):
        return receipt_amplify_scene(policy, case)
    if case.startswith("checkpoint-triage-"):
        return receipt_triage_scene(policy, case)
    if case.startswith("checkpoint-stage-"):
        return receipt_stage_scene(policy, case)
    if case.startswith("checkpoint-splice-"):
        return receipt_splice_scene(policy, case)
    if case.startswith("checkpoint-relocate-"):
        return receipt_relocate_scene(policy, case)
    if case.startswith("checkpoint-expand-"):
        return receipt_expand_scene(policy, case)
    if case.startswith("checkpoint-intern-"):
        return receipt_intern_scene(policy, case)
    if case.startswith("checkpoint-extend-"):
        return receipt_extend_scene(policy, case)
    if case.startswith("checkpoint-record-"):
        return receipt_record_scene(policy, case)
    if case.startswith("checkpoint-prefix-"):
        return receipt_prefix_scene(policy, case)
    if case.startswith("checkpoint-meter-"):
        return receipt_meter_scene(policy, case)
    if case.startswith("checkpoint-penalty-"):
        return receipt_penalty_scene(policy, case)
    if case.startswith("checkpoint-relief-"):
        return receipt_relief_scene(policy, case)
    if case.startswith("checkpoint-chain-"):
        return receipt_chain_scene(policy, case)
    if case.startswith("checkpoint-pins-"):
        return receipt_pins_scene(policy, case)
    if case.startswith("checkpoint-roles-"):
        return receipt_roles_scene(policy, case)
    if case.startswith("checkpoint-cut-"):
        return receipt_cut_scene(policy, case)
    if case.startswith("checkpoint-rebalance-"):
        return receipt_rebalance_scene(policy, case)
    if case.startswith("checkpoint-rescale-"):
        return receipt_rescale_scene(policy, case)
    if case.startswith("checkpoint-reprice-"):
        return receipt_reprice_scene(policy, case)
    if case.startswith("checkpoint-peakcost-"):
        return receipt_peakcost_scene(policy, case)
    if case.startswith("checkpoint-peakplan-"):
        return receipt_peakplan_scene(policy, case)
    if case.startswith("checkpoint-peakcore-"):
        return receipt_peakcore_scene(policy, case)
    if case.startswith("checkpoint-peakmust-"):
        return receipt_peakmust_scene(policy, case)
    if case.startswith("checkpoint-peakproof-"):
        return receipt_peakproof_scene(policy, case)
    if case.startswith("checkpoint-peakstop-"):
        return receipt_peakstop_scene(policy, case)
    if case.startswith("checkpoint-peakrank-"):
        return receipt_peakrank_scene(policy, case)
    if case.startswith("checkpoint-peakrange-"):
        return receipt_peakrange_scene(policy, case)
    if case.startswith("checkpoint-peakgrid-"):
        return receipt_peakgrid_scene(policy, case)
    if case.startswith("checkpoint-peakmass-"):
        return receipt_peakmass_scene(policy, case)
    if case.startswith("checkpoint-peakset-"):
        return receipt_peakset_scene(policy, case)
    if case.startswith("checkpoint-censor-"):
        return receipt_censor_scene(policy, case)
    if case.startswith("checkpoint-exposure-"):
        return receipt_exposure_scene(policy, case)
    if case.startswith("checkpoint-lapse-"):
        return receipt_lapse_scene(policy, case)
    if case.startswith("checkpoint-unlink-"):
        return receipt_unlink_scene(policy, case)
    if case.startswith("checkpoint-cluster-"):
        return receipt_cluster_scene(policy, case)
    if case.startswith("checkpoint-lineage-"):
        return receipt_lineage_scene(policy, case)
    if case.startswith("checkpoint-dispute-"):
        return receipt_dispute_scene(policy, case)
    if case.startswith("checkpoint-suspect-"):
        return receipt_suspect_scene(policy, case)
    if case.startswith("checkpoint-outage-"):
        return receipt_outage_scene(policy, case)
    if case.startswith("checkpoint-dropcut-"):
        return receipt_dropcut_scene(policy, case)
    if case.startswith("checkpoint-batchcut-"):
        return receipt_batchcut_scene(policy, case)
    if case.startswith("checkpoint-tally-"):
        return receipt_tally_scene(policy, case)
    if case.startswith("checkpoint-omit-"):
        return receipt_omit_scene(policy, case)
    if case.startswith("checkpoint-origin-"):
        return receipt_origin_scene(policy, case)
    if case.startswith("checkpoint-join-"):
        return receipt_join_scene(policy, case)
    if case.startswith("checkpoint-stamp-"):
        return receipt_stamp_scene(policy, case)
    if case.startswith("checkpoint-proof-"):
        return receipt_proof_scene(policy, case)
    if case.startswith("checkpoint-explain-"):
        return receipt_explain_scene(policy, case)
    if case.startswith("checkpoint-precision-"):
        return receipt_precision_scene(policy, case)
    if case.startswith("checkpoint-round-"):
        return receipt_round_scene(policy, case)
    if case.startswith("checkpoint-decompose-"):
        return receipt_decompose_scene(policy, case)
    if case.startswith("checkpoint-mixture-"):
        return receipt_mixture_scene(policy, case)
    if case.startswith("checkpoint-shift-"):
        return receipt_shift_scene(policy, case)
    if case.startswith("checkpoint-calibrate-"):
        return receipt_calibrate_scene(policy, case)
    if case.startswith("checkpoint-stops-"):
        return receipt_stops_scene(policy, case)
    if case.startswith("checkpoint-binomial-"):
        return receipt_binomial_scene(policy, case)
    if case.startswith("checkpoint-capacity-"):
        return receipt_capacity_scene(policy, case)
    if case.startswith("checkpoint-count-"):
        return receipt_count_scene(policy, case)
    if case.startswith("checkpoint-construct-"):
        return receipt_construct_scene(policy, case)
    if case.startswith("checkpoint-layout-"):
        return receipt_layout_scene(policy, case)
    if case.startswith("checkpoint-volume-"):
        return receipt_volume_scene(policy, case)
    if case.startswith("checkpoint-route-diff-"):
        return receipt_route_diff_scene(policy, case)
    if case.startswith("checkpoint-routes-"):
        return receipt_routes_scene(policy, case)
    if case.startswith("checkpoint-shards-"):
        return receipt_shards_scene(policy, case)
    if case.startswith("checkpoint-refine-"):
        return receipt_refine_scene(policy, case)
    if case.startswith("checkpoint-verdict-"):
        return receipt_verdict_scene(policy, case)
    if case.startswith("checkpoint-diagnose-"):
        return receipt_diagnose_scene(policy, case)
    if case.startswith("checkpoint-leaveout-"):
        return receipt_leaveout_scene(policy, case)
    if case.startswith("checkpoint-attribution-"):
        return receipt_attribution_scene(policy, case)
    if case.startswith("checkpoint-overrun-"):
        return receipt_overrun_scene(policy, case)
    if case.startswith("checkpoint-backtest-"):
        return receipt_backtest_scene(policy, case)
    if case.startswith("checkpoint-tune-"):
        return receipt_tune_scene(policy, case)
    if case.startswith("checkpoint-grace-"):
        return receipt_grace_scene(policy, case)
    if case.startswith("checkpoint-unpin-"):
        return receipt_unpin_scene(policy, case)
    if case.startswith("checkpoint-batchpin-"):
        return receipt_batchpin_scene(policy, case)
    if case.startswith("checkpoint-delete-"):
        return receipt_delete_scene(policy, case)
    if case.startswith("checkpoint-sweep-"):
        return receipt_sweep_scene(policy, case)
    if case.startswith("checkpoint-quota-"):
        return receipt_quota_scene(policy, case)
    if case.startswith("checkpoint-fanin-"):
        return receipt_fanin_scene(policy, case)
    if case.startswith("checkpoint-multi-"):
        return multi_receipt_scene(policy, case)
    if case.startswith("checkpoint-stream-"):
        return archive_stream_scene(policy, case)
    if case.startswith("checkpoint-pin-"):
        return archive_pin_scene(policy, case)
    if case.startswith("checkpoint-index-"):
        return receipt_index_scene(policy, case)
    if case.startswith("checkpoint-block-"):
        return receipt_block_scene(policy, case)
    if case.startswith("checkpoint-bridge-"):
        return receipt_bridge_scene(policy, case)
    if case.startswith("checkpoint-ring-"):
        return receipt_ring_scene(policy, case)
    if case.startswith("checkpoint-signal-"):
        return receipt_signal_scene(policy, case)
    if case.startswith("checkpoint-park-"):
        return receipt_park_scene(policy, case)
    if case.startswith("checkpoint-waiters-"):
        return receipt_waiters_scene(policy, case)
    if case.startswith("checkpoint-route-"):
        return route_review_scene(policy, case)
    if case.startswith("checkpoint-drain-"):
        return drain_review_scene(policy, case)
    if case.startswith("checkpoint-race-"):
        return review_race_scene(policy, case)
    if case.startswith("checkpoint-rank-"):
        return rank_sources_scene(policy, case)
    if case.startswith("checkpoint-sources-"):
        return review_sources_scene(policy, case)
    if case.startswith("checkpoint-ground-"):
        return ground_scene(policy, case)
    if case.startswith("checkpoint-reconcile-"):
        return reconcile_scene(policy, case)
    if case.startswith("checkpoint-transfer-"):
        return transfer_scene(policy, case)
    if case.startswith("checkpoint-replan-"):
        return replan_scene(policy, case)
    if case.startswith("checkpoint-minimax-"):
        return minimax_scene(policy, case)
    if case.startswith("checkpoint-probe-"):
        return probe_scene(policy, case)
    if case.startswith("checkpoint-trigger-"):
        return trigger_scene(policy, case)
    if case.startswith("checkpoint-rechunk-"):
        return rechunk_scene(policy, case)
    if case.startswith("checkpoint-chunk-"):
        return chunk_scene(policy, case)
    if case.startswith("checkpoint-revision-"):
        return revision_scene(policy, case)
    if case.startswith("checkpoint-suffix-"):
        return suffix_scene(policy, case)
    if case.startswith("checkpoint-history-"):
        return history_scene(policy, case)
    if case.startswith("checkpoint-choice-"):
        return choice_scene(policy, case)
    if case.startswith("checkpoint-merge-"):
        return merge_scene(policy, case)
    if case.startswith("checkpoint-rebase-"):
        return rebase_scene(policy, case)
    if case.startswith("checkpoint-review-"):
        return review_scene(policy, case)
    if case.startswith("checkpoint-repair-"):
        return repair_scene(policy, case)
    if case.startswith("checkpoint-parse-"):
        return parse_scene(policy, case)
    if case.startswith("checkpoint-findings-"):
        return findings_scene(policy, case)
    if case.startswith("checkpoint-consume-"):
        return consume_scene(policy, case)
    if case.startswith("checkpoint-spool-"):
        return spool_scene(policy, case)
    if case.startswith("checkpoint-detach-"):
        return detach_scene(policy, case)
    if case.startswith("checkpoint-pressure-"):
        return pressure_scene(policy, case)
    if case.startswith("checkpoint-view-"):
        return view_scene(policy, case)
    if case.startswith("checkpoint-audit-"):
        return audit_scene(policy, case)
    if case.startswith("checkpoint-ack-"):
        return ack_scene(policy, case)
    if case.startswith("checkpoint-claim-"):
        return claim_scene(policy, case)
    if case.startswith("checkpoint-scan-"):
        return scan_scene(policy, case)
    if case.startswith("checkpoint-finish-"):
        return finish_scene(policy, case)
    if case.startswith("checkpoint-grant-"):
        return grant_scene(policy, case)
    if case.startswith("checkpoint-share-"):
        return share_scene(policy, case)
    if case.startswith("checkpoint-credit-"):
        return credit_scene(policy, case)
    if case.startswith("checkpoint-refill-"):
        return refill_scene(policy, case)
    if case.startswith("checkpoint-watermark-"):
        return watermark_scene(policy, case)
    if case.startswith("checkpoint-receipt-"):
        return receipt_scene(policy, case)
    if case.startswith("checkpoint-publish-"):
        return publish_scene(policy, case)
    if case.startswith("checkpoint-fence-"):
        return fence_scene(policy, case)
    if case.startswith("checkpoint-commit-"):
        return commit_scene(policy, case)
    if case.startswith("checkpoint-delivery-"):
        return delivery_scene(policy, case)
    if case.startswith("checkpoint-outbox-"):
        return outbox_scene(policy, case)
    if case.startswith("checkpoint-reserve-"):
        return reserve_scene(policy, case)
    if case.startswith("checkpoint-snapshot-"):
        return snapshot_scene(policy, case)
    if case.startswith("checkpoint-action-"):
        return action_scene(policy, case)
    if case.startswith("checkpoint-timer-"):
        return timer_scene(policy, case)
    if case.startswith("checkpoint-wake-"):
        return wake_scene(policy, case)
    if case.startswith("checkpoint-lease-"):
        return lease_scene(policy, case)
    if case.startswith("checkpoint-seal-"):
        return seal_scene(policy, case)
    if case.startswith("checkpoint-replay-"):
        return replay_scene(policy, case)
    if case.startswith("checkpoint-batch-"):
        return batch_scene(policy, case)
    if case.startswith("checkpoint-gap-"):
        return gap_scene(policy, case)
    if case.startswith("checkpoint-fetch-"):
        return fetch_scene(policy, case)
    if case == "checkpoint-demo":
        return ("工具、分析、报告三条流分别落盘到第 3、4、3 条。",
                "分析第 2 条依赖工具第 4 条，报告第 2 条依赖分析第 3 条。",
                "报告第 1 条只依赖工具第 1 条。重启后每条流最多能读到哪里？")
    recover = policy.consistent_prefixes
    if recover is None:
        raise ValueError("需要 LAB-421")
    edges = checkpoint_edges()
    before = recover({"tools": 3, "analysis": 4, "report": 3}, edges)
    if before != {"tools": 3, "analysis": 1, "report": 1}:
        raise ValueError("分析回退后要重新检查报告，不能留下依赖缺失的后缀")
    lines = ("恢复工具 3 条、分析 1 条、报告 1 条。其余记录仍保留在原日志中。",)
    if case == "checkpoint-catchup":
        after = recover({"tools": 4, "analysis": 4, "report": 3}, edges)
        if after != {"tools": 4, "analysis": 4, "report": 3}:
            raise ValueError("工具日志补齐后，请从原始落盘位置重新计算")
        return (*lines, "工具第 4 条落盘后，分析和报告都能完整恢复。")
    return lines
