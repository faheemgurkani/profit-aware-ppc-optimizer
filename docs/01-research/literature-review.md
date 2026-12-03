# Literature review

**Purpose.** This document places each project component in the existing research. It justifies the method choices and states what is *not* new. SE-807 §4 says: "not a claim of inventing an entirely new algorithm". The research proposal (§8) asks that the final contribution be chosen *after* reviewing related work.

**Status.** v2 (3 Dec 2026, T-X2). Every reference below was checked against an authoritative record: the Crossref DOI registry, the arXiv API, the JMLR site, the NeurIPS proceedings, or the publisher's page. Page ranges and DOIs come from those records. Verification method and outcome are in §9.

---

## 1. Sponsored search and online advertising

**Auction mechanics.** Sponsored search auctions are modelled as generalised second-price (GSP) auctions (Edelman, Ostrovsky & Schwarz, 2007; Varian, 2007). Two practical results follow. First, the price paid per click is set by the next-ranked competitor, so CPC is below the bid. Second, the relationship between bid and position, and so between bid and clicks, is monotone but saturating and depends on the competition. Our simulator uses a saturating logistic bid response to reproduce both (`simulator-design.md`). The decision engine **does not** assume that this curve is known.

**Economics of keywords and positions.** Empirical work on sponsored search shows that position affects CTR much more than it affects conversion rate. It also shows that the most profitable position is often not the top one (Ghose & Yang, 2009; Agarwal, Hosanagar & Smith, 2011). This supports our use of **profit**, rather than clicks or ACOS, as the objective, and our conservative bid steps.

**Measurement limits.** Large field experiments find that the returns measured from observational ad data can be badly overstated. Blake, Nosko & Tadelis (2015) found that brand-keyword search ads at eBay had close to zero incremental effect. Lewis & Rao (2015) show that ad effects are statistically very hard to measure. Bottou et al. (2013) formalise counterfactual reasoning for ad systems and explain why logged data cannot directly answer "what if we had bid differently". **Implication:** our offline results come from a **simulator with known ground truth** and are reported as scenario estimates (SE-807 §9). Any real-world claim would need controlled live tests.

**Real-time bidding and bid optimisation.** The display-advertising RTB literature derives optimal bids as functions of predicted CTR/CVR and value per conversion. In the simplest case the optimal bid is proportional to *p̂ × value* (Perlich et al., 2012; Zhang, Yuan & Wang, 2014; Wang, Zhang & Yuan, 2017, a survey). Our bid target *b\* = p̂·c·(1−τ)* is this linear rule with value = contribution margin instead of revenue. RL-based bidding exists (Cai et al., 2017) but needs a reliable environment. The research proposal (§5.4) puts RL behind "a reliable simulation environment". We schedule it as extension E2 (bandits first).

**Keyword selection.** Rusmevichientong & Williamson (2006) treat choosing profitable keywords under a budget as an adaptive explore/exploit problem. This is an early precedent both for our "collect more data" action and for the bandit extension.

## 2. Conversion-rate prediction under sparsity

**Industrial response prediction.** Large-scale CTR/CVR prediction usually relies on regularised logistic regression with hashed features (McMahan et al., 2013; Chapelle, Manavoglu & Rosales, 2015), on GBDT feature transforms (He et al., 2014), and on multi-task models that handle sample-selection bias between impressions, clicks and conversions (Ma et al., 2018, ESMM). Our setting differs. We have **aggregated** report rows (term × period), not user-level events, and much less data. So we predict a *binomial rate* with click weights, not individual clicks.

**Delayed feedback.** Conversions arrive after clicks. If this is ignored, recent CVR is biased downward (Chapelle, 2014). We handle it by excluding the provisional final 7 days from targets, and the simulator reproduces the lag explicitly.

**Gradient-boosted trees.** XGBoost (Chen & Guestrin, 2016), LightGBM (Ke et al., 2017) and CatBoost (Prokhorenkova et al., 2018) are strong defaults for tabular data. LightGBM's `cross_entropy` objective accepts labels in [0, 1] with instance weights. This lets us fit observed CVR weighted by clicks, which is equivalent to a binomial likelihood (LightGBM docs, *Parameters → objective*).

**Empirical Bayes shrinkage.** For sparse rates, the classical approach is to shrink each unit's raw rate toward a group prior. A Beta–Binomial model gives posterior mean *(α + O)/(α + β + K)* (Efron & Morris, 1975; Casella, 1985). This *is* the "historical average done properly" and is a strong baseline that complex models must beat. SE-807 §9 asks us to "report errors on low-click keywords", and this is the model most likely to win there.

## 3. Calibration and uncertainty

**Calibration.** Decisions that use *p̂·c* need **calibrated** probabilities, not just a correct ranking. Niculescu-Mizil & Caruana (2005) show that boosted trees are often mis-calibrated. Guo et al. (2017) introduce the ECE and reliability-diagram practice for modern models. Proper scoring rules (log loss, Brier score) reward calibration and sharpness together (Gneiting & Raftery, 2007). So model selection uses log loss and Brier score, with ECE as a diagnostic.

**Predictive intervals.** We use two complementary sources of uncertainty. The first is (a) **Bayesian posteriors** from the Beta–Binomial model, which come naturally from click counts. The second is (b) **split-conformal prediction** (Vovk, Gammerman & Shafer, 2005; Angelopoulos & Bates, 2021), which gives distribution-free coverage for any point model, including LightGBM. Abstaining when intervals are wide is a form of *selective prediction*. We report the abstention rate alongside the unsafe-action rate, which is the trade-off SE-807 RQ3 asks about.

## 4. Query–product relevance

**Lexical baselines.** TF-IDF cosine similarity and BM25 (Robertson & Zaragoza, 2009) are still strong first-stage relevance signals in product search.

**Neural semantic matching.** Sentence-BERT (Reimers & Gurevych, 2019) produces sentence embeddings for efficient bi-encoder similarity. Pretrained MiniLM-based models (`all-MiniLM-L6-v2`) are a standard, CPU-friendly choice. Cross-encoders score the query and product text *jointly*. They are more accurate but much slower, so they serve as our upper-bound reference.

**Benchmark data.** The **Shopping Queries Dataset (ESCI)** (Reddy et al., 2022) provides about 130k difficult real Amazon queries and about 2.6M human relevance judgements, labelled **E**xact / **S**ubstitute / **C**omplement / **I**rrelevant. It was released for the KDD Cup 2022. It is the only large public dataset of *Amazon* query–product relevance, which makes it the natural evaluation set for SE-807 §5.3. Binary collapsing (E+S vs C+I) matches the advertising question: "would a click on this term plausibly convert for *this* product?"

**Annotation reliability.** We report inter-annotator agreement for our in-domain labelled sample with Cohen's κ (Cohen, 1960) for pairs and Fleiss' κ (Fleiss, 1971) for three raters.

## 5. Evaluation methodology for time-ordered data

Random K-fold CV leaks future information on temporal data. We use **rolling-origin (expanding-window) evaluation** (Hyndman & Athanasopoulos, *Forecasting: Principles and Practice*, 3rd ed.; Bergmeir & Benítez, 2012), with a held-out final period. For comparing models we use paired bootstrap confidence intervals on per-row loss differences. For comparing several policies across simulator replications we use the Wilcoxon signed-rank test, following Demšar (2006).

## 6. Adaptive decision-making (extensions)

Thompson sampling with Beta posteriors (Chapelle & Li, 2011) fits naturally on top of our Beta–Binomial model: sample a CVR, compute EV, then choose a bid. Contextual bandits (Li et al., 2010) generalise this across terms. These belong to extension E2 and are evaluated only inside the simulator.

## 7. Explainability

SHAP (Lundberg & Lee, 2017) gives consistent per-prediction feature attributions for tree models through TreeSHAP. We pair these with **rule-level reason codes**, because the *decision* (not only the prediction) must be explained. The research proposal's LLM assistant (E1) may only paraphrase engine outputs and evidence. It is never a source of decisions (SE-807 §5.5).

## 8. Gap and positioning

| Common practice (sellers & rule tools) | Gap | This project |
|---|---|---|
| ACOS targets per campaign | Ignores product margin | Contribution-based EV/click, break-even per product |
| "Negate after N clicks w/o sale" | Many false negatives on sparse terms (domain primer §5) | Shrinkage + interval gates + abstention |
| Raw historical CVR | High variance at low clicks | EB / calibrated GBM with intervals |
| Keyword lists by intuition | No relevance check | ESCI-validated relevance scoring (never sole reason to negate) |
| Black-box automation | Low trust | Reason codes + evidence + SHAP |

**Candidate contribution.** We claim no new algorithm. The contribution is the *combination* of these components and an **ablation study** of profit-awareness, relevance and uncertainty gates in a ground-truth simulator, measured by true profit and by unsafe actions. This is exactly the framing of SE-807 §4 and §9.

---

## References

- Agarwal, A., Hosanagar, K., & Smith, M. D. (2011). Location, location, location: An analysis of profitability of position in online advertising markets. *Journal of Marketing Research*, 48(6), 1057–1073. doi:10.1509/jmr.08.0468
- Angelopoulos, A. N., & Bates, S. (2021). A gentle introduction to conformal prediction and distribution-free uncertainty quantification. arXiv:2107.07511 (preprint).
- Bergmeir, C., & Benítez, J. M. (2012). On the use of cross-validation for time series predictor evaluation. *Information Sciences*, 191, 192–213. doi:10.1016/j.ins.2011.12.028
- Blake, T., Nosko, C., & Tadelis, S. (2015). Consumer heterogeneity and paid search effectiveness: A large-scale field experiment. *Econometrica*, 83(1), 155–174. doi:10.3982/ECTA12423
- Bottou, L., et al. (2013). Counterfactual reasoning and learning systems: The example of computational advertising. *Journal of Machine Learning Research*, 14. arXiv:1209.2355.
- Cai, H., et al. (2017). Real-time bidding by reinforcement learning in display advertising. In *Proc. WSDM* (pp. 661–670). doi:10.1145/3018661.3018702. arXiv:1701.02490.
- Casella, G. (1985). An introduction to empirical Bayes data analysis. *The American Statistician*, 39(2), 83–87. doi:10.1080/00031305.1985.10479400
- Chapelle, O. (2014). Modeling delayed feedback in display advertising. In *Proc. KDD* (pp. 1097–1105). doi:10.1145/2623330.2623634
- Chapelle, O., & Li, L. (2011). An empirical evaluation of Thompson sampling. In *Advances in Neural Information Processing Systems 24* (pp. 2249–2257).
- Chapelle, O., Manavoglu, E., & Rosales, R. (2015). Simple and scalable response prediction for display advertising. *ACM Transactions on Intelligent Systems and Technology*, 5(4), 1–34. doi:10.1145/2532128
- Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In *Proc. KDD* (pp. 785–794). doi:10.1145/2939672.2939785. arXiv:1603.02754.
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37–46. doi:10.1177/001316446002000104
- Demšar, J. (2006). Statistical comparisons of classifiers over multiple data sets. *Journal of Machine Learning Research*, 7, 1–30.
- Edelman, B., Ostrovsky, M., & Schwarz, M. (2007). Internet advertising and the generalized second-price auction: Selling billions of dollars worth of keywords. *American Economic Review*, 97(1), 242–259. doi:10.1257/000282807780323523
- Efron, B., & Morris, C. (1975). Data analysis using Stein's estimator and its generalizations. *Journal of the American Statistical Association*, 70(350), 311–319. doi:10.1080/01621459.1975.10479864
- Fleiss, J. L. (1971). Measuring nominal scale agreement among many raters. *Psychological Bulletin*, 76(5), 378–382. doi:10.1037/h0031619
- Ghose, A., & Yang, S. (2009). An empirical analysis of search engine advertising: Sponsored search in electronic markets. *Management Science*, 55(10), 1605–1622. doi:10.1287/mnsc.1090.1054
- Gneiting, T., & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, 102(477), 359–378. doi:10.1198/016214506000001437
- Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On calibration of modern neural networks. In *Proc. ICML*. arXiv:1706.04599.
- He, X., et al. (2014). Practical lessons from predicting clicks on ads at Facebook. In *Proc. ADKDD* (pp. 1–9). doi:10.1145/2648584.2648589
- Hyndman, R. J., & Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3rd ed.). OTexts. https://otexts.com/fpp3/
- Ke, G., et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. In *Advances in Neural Information Processing Systems 30* (pp. 3146–3154).
- Lewis, R. A., & Rao, J. M. (2015). The unfavorable economics of measuring the returns to advertising. *Quarterly Journal of Economics*, 130(4), 1941–1973. doi:10.1093/qje/qjv023
- Li, L., Chu, W., Langford, J., & Schapire, R. E. (2010). A contextual-bandit approach to personalized news article recommendation. In *Proc. WWW* (pp. 661–670). doi:10.1145/1772690.1772758. arXiv:1003.0146.
- Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. In *Advances in Neural Information Processing Systems 30*. arXiv:1705.07874.
- Ma, X., et al. (2018). Entire space multi-task model: An effective approach for estimating post-click conversion rate. In *Proc. SIGIR* (pp. 1137–1140). doi:10.1145/3209978.3210104. arXiv:1804.07931.
- McMahan, H. B., et al. (2013). Ad click prediction: A view from the trenches. In *Proc. KDD* (pp. 1222–1230). doi:10.1145/2487575.2488200
- Niculescu-Mizil, A., & Caruana, R. (2005). Predicting good probabilities with supervised learning. In *Proc. ICML* (pp. 625–632). doi:10.1145/1102351.1102430
- Perlich, C., et al. (2012). Bid optimizing and inventory scoring in targeted online advertising. In *Proc. KDD* (pp. 804–812). doi:10.1145/2339530.2339655
- Prokhorenkova, L., et al. (2018). CatBoost: Unbiased boosting with categorical features. In *Advances in Neural Information Processing Systems 31*. arXiv:1706.09516.
- Reddy, C. K., et al. (2022). Shopping Queries Dataset: A large-scale ESCI benchmark for improving product search. arXiv:2206.06588 (preprint). Data: https://github.com/amazon-science/esci-data
- Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. In *Proc. EMNLP-IJCNLP* (pp. 3980–3990). doi:10.18653/v1/D19-1410. arXiv:1908.10084.
- Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389. doi:10.1561/1500000019
- Rusmevichientong, P., & Williamson, D. P. (2006). An adaptive algorithm for selecting profitable keywords for search-based advertising services. In *Proc. ACM EC* (pp. 260–269). doi:10.1145/1134707.1134736
- Varian, H. R. (2007). Position auctions. *International Journal of Industrial Organization*, 25(6), 1163–1178. doi:10.1016/j.ijindorg.2006.10.002
- Vovk, V., Gammerman, A., & Shafer, G. (2005). *Algorithmic Learning in a Random World*. Springer. doi:10.1007/b106715
- Wang, J., Zhang, W., & Yuan, S. (2017). Display advertising with real-time bidding (RTB) and behavioural targeting. *Foundations and Trends in Information Retrieval*, 11(4–5), 297–435. doi:10.1561/1500000049. arXiv:1610.03013.
- Zhang, W., Yuan, S., & Wang, J. (2014). Optimal real-time bidding for display advertising. In *Proc. KDD* (pp. 1077–1086). doi:10.1145/2623330.2623633

## 9. Reference verification (T-X2, 3 Dec 2026)

| Source of truth | References checked |
|---|---|
| Crossref DOI registry (title, venue, year, volume, issue, pages) | Agarwal; Bergmeir; Blake; Cai; Casella; Chapelle 2014; Chapelle et al. 2015; Chen; Cohen; Edelman; Efron & Morris; Fleiss; Ghose & Yang; Gneiting; He; Lewis & Rao; Li; Ma; McMahan; Niculescu-Mizil; Perlich; Reimers; Rusmevichientong; Varian; Vovk; Wang et al.; Zhang |
| arXiv API (title, first author, year) | Angelopoulos; Bottou; Cai; Chen; Guo; Li; Lundberg; Ma; Prokhorenkova; Reddy; Reimers; Wang et al. |
| Venue sites | Demšar (jmlr.org, JMLR 7, 1–30); Chapelle & Li (NeurIPS proceedings, pp. 2249–2257); Ke (NeurIPS proceedings, pp. 3146–3154); Robertson & Zaragoza (now publishers: 3(4), 333–389. The Crossref record for this DOI carries different e-book metadata, so the publisher's citation is kept) |

**Outcome:** every reference exists as cited, and no author, title, venue or year errors were found. Page ranges and DOIs were added from the records. Chapelle et al. (TIST 5(4)) is dated 2014 in Crossref (online) and January 2015 by the journal issue; 2015 is kept.
