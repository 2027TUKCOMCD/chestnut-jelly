# 요구사항 — 라이프로그 기반 스트레스 예측과 주간 회고

## 개발 범위

iOS·Android 동의 수집, 공통 서버, 스트레스 예측 실험, 피로·스트레스 주간 회고를 개발한다. 공개 데이터에서는 [Data-centric AI 평가 프로토콜](../research/protocol.md)에 따라 데이터 구성과 워치 사용 조건별 예측 손실을 비교하고, 실기기에서 연동을 확인한다. 고정 테스트에서 워치 추가 이득이 일관되게 입증되지 않아 현재 동작에서는 실시간 스트레스 확률 공개를 보류하고, 결측·개인차를 반영한 실증 평가와 보류 사유·7일 회고 제공에 집중한다. 실시간 모델 서빙·폰 로그·SHAP 설명은 [장기 확장안](../architecture/future.md)으로 분리한다. 하드웨어 제작, 워치 전용 앱, 진단·처방, 상용·외부 서버 배포와 임상 효과 입증은 범위에서 제외한다.

## 기존 대안 대비 차별성과 포지셔닝

- **문제 빈도와 적용 범위** — 걸음·심박·수면 관측과 피로·스트레스 자가 기록은 매일 발생하고 7일 단위로 회고한다. 고정 테스트에서도 ETRI 관측 부족 35.2%(32/91일), PMData 수면 결측 45.0%로 기록 누락이 빈번하다(`references/findings/results.md`, [외부 참고자료](../README.md#외부-참고자료)). 다만 진단·처방 같은 임상적 고강도 개입이 아닌 일상 회고와 데이터 품질 인식을 목적으로 한다.
- **현재 동작과 확장안 구분** — 현재 앱·서버는 원본과 일치하는 7일 회고와 예측 보류 사유를 제공한다. 확률 서빙과 SHAP 기반 요인 설명은 검증 근거를 확보한 뒤 검토할 [장기 확장안](../architecture/future.md)이다.

| 유사 서비스 | 주요 제공 기능 | 확인된 한계 |
| --- | --- | --- |
| Apple Health (State of Mind · Vitals) [1] | 일일·순간 감정 기록과 7일 개인 기준선 이탈 알림 기본 제공 | iOS 생태계 종속, 기준·알고리즘 비공개, 워치 추가 예측 가치 미검증 |
| Samsung Health (Energy Score) · Garmin (Body Battery) [18] | 수면·활동·심박/HRV 기반 일일 컨디션·스트레스 점수 상시 제공 | 제조사 종속, 관측 부족 시에도 블랙박스 점수 상시 노출 |
| Exist.io [15] | 크로스플랫폼 라이프로그(Apple Health·Garmin·Oura 등) + 주관적 기분·스트레스 기록 + 자동 상관·주간 회고 | 결측·관측 범위 부족 맥락을 드러내지 않는 단순 상관 제시 |
| Bearable [16] | iOS·Android(HealthKit/Health Connect) 연동 + 스트레스·피로·증상 다요인 추적 | 다항목 수동 입력 부담(tracking fatigue), 대량 감소 교체 경고 부재 |
| Welltory · 하루콩 [17] | HealthKit/Health Connect HRV 스트레스 점수(Welltory) 또는 저마찰 감정 기록·주간 요약(하루콩) | 자가 기록 기준선 대비 워치 순증 예측 이득 미검증, 생체신호 결측 통합 미흡 |

위 한계에서 도출한 **3대 개선 전략**을 기능·설계에 다음과 같이 연결한다.

1. **`0 ≠ 미관측` · 대량 감소 경고** — 관측값 `0보`와 `기록 없음`을 구분하고 0건·절반 이하 감소 시 교체 경고를 표시한다 (`FR-02`, `FR-03`, `FR-05`, `NFR-02`).
2. **근거·관측 부족 시 예측 보류** — 블랙박스 점수 대신 예측 보류 사유를 반환하고 연구와 서비스를 분리한다 (`FR-06`, `NFR-04`, `decision-4`).
3. **자가 기록 기준선 대비 워치 순증 이득 실증** — 동일 사람·날짜·누수 차단 기준으로 Data-centric AI 비교를 수행한다 (`NFR-03`, `decision-3`).

| 설계 근거 (아래 참고문헌 번호) | 서비스에 반영할 내용 | 관련 요구사항 |
| --- | --- | --- |
| 개인차와 소표본 예측 [6–8, 11–14] | 개인 기준선과 최근 변화량을 오프라인 모델에 반영하고 주간 회고에 평소 대비 증감을 표시한다. | FR-05, FR-06, NFR-03 |
| 연속 결측과 관측 신선도 [9, 10] | 관측값 0과 기록 누락을 구분한다. | FR-02, FR-05, NFR-02 |
| 건강 기록 연동과 라이프로그 예측 [1–5, 11] | 동의한 워치·건강 기록과 자가 기록을 주간 회고에서 함께 보고, 검증된 추가 이득을 확보하면 [장기 확장안](../architecture/future.md)에서 폰 로그·확률 추정·주요 특징 설명을 검토한다. | FR-01, FR-03, FR-04, FR-06–08, NFR-04 |

## 기능 · 비기능 요구사항

| ID | 요구사항 | 수용 기준 |
| --- | --- | --- |
| FR-01 | 사용자 인증 및 데이터 분리 | 인증 없이 개인 기록 접근 불가, 다른 사용자 기록 접근 차단 |
| FR-02 | 권한 기반 기록 수집 | 허용 범위에서 조회하며 빈 결과를 무조건 권한 거부로 단정하지 않음 |
| FR-03 | 동기화 및 재전송 | 동일 데이터 재전송 시 건수·집계가 증가하지 않고 수정·삭제 반영 규칙 제공 |
| FR-04 | 자가 기록 관리 | 두 앱에서 현지 오늘과 직전 6일 중 선택한 날짜의 피로·스트레스 1~5점 입력·수정, 다른 날짜 유지, 범위 밖 점수 거부 |
| FR-05 | 일일 요약 | 항목별 값·단위·기록 유무(미관측 ≠ 0 구분)·조회 기간 표시 |
| FR-06 | 상태 분석 | 현재 동작은 오전 11시 기준 입력 저장 시각과 예측 보류 사유를 반환. 검증 근거 확보 후 확률·모델 버전·분석 기준 시각 반환은 [장기 확장안](../architecture/future.md)으로 분리 |
| FR-07 | 주간 리포트 | 최근 7일 추이, 관측일 수, 자가 기록을 함께 표시 |
| FR-08 | 데이터 삭제 | 본인 서버 기록 및 파생 결과 삭제, 기기 건강 앱 원본과의 차이 안내 |
| NFR-01 | 전송·인증 정보 보호 | HTTPS 사용(리디렉션 차단), 영구 보관 시 기기 보안 저장소 사용(iOS Keychain, Android 메모리 보관), 로그·추적 스팬에 토큰·원본 기록 미포함 |
| NFR-02 | 데이터 품질 | 단위·시간대·출처·관측 범위 유지, 미관측과 0 엄격 구분 |
| NFR-03 | 재현 가능한 분석 | 동일한 사용자·날짜와 모델 설정에서 데이터 구성별 손실·관측 품질·워치 적용률을 비교하고 입력 버전·분할·특징 정의·설정·결과를 기록 |
| NFR-04 | 결과 이해 가능성 | 현재 동작은 자가 기록 변화량과 예측 보류 사유를 구분해 비임상 맥락으로 안내. [장기 확장안](../architecture/future.md)의 모델 추정값·영향 특징도 자가 기록과 구분하고 인과관계로 설명하지 않음 |
| NFR-05 | 장애 대응 · 원자성 | 전송 실패 시 재시도 가능, 실패 전송으로 기존 정상 기록이 부분 손상되지 않음 |
| NFR-06 | REST API 준수 | 리소스별 URI, 작업에 맞는 HTTP 메서드·상태 코드 사용. 각 요청은 클라이언트 세션 없이 처리 가능 |
| NFR-07 | 응답 성능 | 사용자별 30일 적재·동시 5명 기준 요약·주간 리포트 API p95 2초 이내 (팀 설정 목표 기준, [검증 계획](../development/testing/plan.md)) |
| NFR-08 | 회고 사용성 | 시범 사용자 5~8명의 주간 회고 문항별 무도움 정답률 80% 이상 (팀 설정 목표 기준; `m-4` 실기기 대조 완료 후 수행 범위 확정, `decision-10`) |

## 주요 위험 및 대응

| ID | 위험 | 대응 및 완료 판단 |
| --- | --- | --- |
| R1 | 데이터 이용 | 2026년 11월 ETRI Lifelog 이용 승인, PMData 독립 평가 확정. [이용 조건](https://epretx.etri.re.kr/dataFileList?id=445&lang=en) 준수 |
| R2 | 실기기 정합성 | 지도교수와 기준을 확인하고 합성 데이터는 앱·API 검증에만 사용 |
| R3 | 입력·척도 차이 | 데이터셋별 독립 평가. 양 플랫폼의 걸음·심박·수면부터 대조 |
| R4 | 소표본 | [평가 프로토콜](../research/protocol.md) 적용 |
| R5 | 일정 지연 | 핵심 지표와 수동 동기화 우선. 자동 동기화·2차 지표는 후순위 (`decision-9`) |
| R6 | 예측 보류 후 가치 약화 | 단순 대시보드화에 대응해 결측·감소 투명성과 자가 기록 대비 변화량 회고에 집중하고, 연구–서비스 경계를 명확히 유지 |
| R7 | 수동 입력·동기화 이중 마찰 | tracking fatigue 완화: 피로·스트레스 2문항 최소 입력, 초안 복구·재전송 유지, 자동 동기화는 후순위 확장안으로 분리 |
| R8 | 로컬 Wi-Fi·재입력 마찰 및 맥락 부재 | 학기 검증 범위(상용·외부 서버 제외) 명시, 주간 회고에 변화량·관측일 수로 최소 맥락 제공 |
| R9 | 팀 역량·1인 집중 편중 | 1차 스프린트 착수 전 팀원 4명 전원 담당 스택 로컬 빌드·테스트 통과를 확인하고 역할 분산 |

종료·피벗 사례인 **Amazon Halo**(2023년 전면 종료 [19])와 **Spire Health**(소비자용 종료·B2B 피벗)는 입력 마찰, 기존 생태계 대비 차별화 부족, 블랙박스 점수 신뢰 저하가 서비스 지속 실패로 이어짐을 보여 준다. 위 R6–R8 대응은 이 교훈을 반영했다.

## 팀과 남은 결정

지도교수 서명 제출본 기준 2세션 5팀이다.

- **실기기 시험 전** — Android 검증 장비와 호환 워치 확보일, 플랫폼 지원 범위를 정한다.
- **검증 환경** — 로컬 Wi-Fi 검증 기준을 유지하며 상용·외부 서버 배포는 범위에서 제외한다.
- **학교 일정 확정 후** — 발표일과 과업별 진행률 기준을 정한다. 발표 후 일자·지적·조치·담당·상태를 기록한다.

## 참고문헌

웹 자료 열람일: 2026-11-17 (유사 서비스·종료 사례 조사: 2027-01-02). 선행 논문 [3][4][6]~[14]는 원문의 서지정보·방법론·수치를 직접 확인하여 인용했으며, 외부 논문의 예측 성능 수치를 본 프로젝트의 실적 근거로 차용하지 않았다.

1. Apple. “Apple Health.” [공식 서비스 소개](https://www.apple.com/health/)
2. Google. “Health Connect.” Android Developers. [공식 개발 문서](https://developer.android.com/health-and-fitness/health-connect)
3. Se Won Oh et al. “Understanding Human Daily Experience Through Continuous Sensing: ETRI Lifelog Dataset 2024.” arXiv:2508.03698, 2025 (ICTC 2025 F09-1). [논문 정보](https://arxiv.org/abs/2508.03698)
4. Seongwan Park, Jieun Woo, Siheon Yang. “MIS-LSTM: Multichannel Image-Sequence LSTM for Sleep Quality and Stress Prediction.” arXiv:2509.11232, 2025 (ICTC 2025 F09-6). [논문 정보](https://arxiv.org/abs/2509.11232)
5. Vajira Thambawita et al. “PMData: A Sports Logging Dataset.” Proceedings of the 11th ACM Multimedia Systems Conference (MMSys '20), pp. 231–236, 2020. [데이터셋 안내](https://datasets.simula.no/pmdata/)
6. Dohyun Bu, Jisoo Han, Soohwa Kwon, Yulim So, Jong-Seok Lee. “Subject-Adaptive Sparse Linear Models for Interpretable Personalized Health Prediction from Multimodal Lifelog Data.” ICTC 2025 (F09-3) / arXiv:2510.02835, 2025. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2025/abs/F09-3.pdf)
7. Se Won Oh et al. “Probability Calibration and Personalization for Multi-Label Lifelog Prediction.” ICTC 2026 (C6-5), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/C6-5.pdf)
8. Seri Oh, Jinyong Park, Jung Kyung Hong, In-Young Yoon, Sejoong Kim. “Beyond the Personal Baseline: What Lifelog Sensors Add to Next-Night Sleep Prediction.” ICTC 2026 (P5-18), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/P5-18.pdf)
9. Tae Ho Kim. “Beyond Missingness Rate: Structured Stress Testing and Feature Contracts for Passive Sensing Data.” ICTC 2026 (P5-12), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/P5-12.pdf)
10. Donghwi Kim. “Freshness Before Support: How Absent-Sensor Rules Define a Multimodal Sleep-Like Endpoint.” ICTC 2026 (P5-13), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/P5-13.pdf)
11. Woochang Lee, Dongjun You. “State, not Trait: Variance Structure Governs What Wearables Can Predict about Sleep.” ICTC 2026 (C6-1 · 장려상), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/C6-1.pdf)
12. Joonmo Jeong, Yoonjae Kim, Minsu Kim, Jong-Ryul Lee. “Structure over Scale: A Multi-Axis Ensemble for Small-Sample Multimodal Lifelog Prediction.” ICTC 2026 (C6-2 · 최우수상), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/C6-2.pdf)
13. Kyubin Kim, Chanho Park, Kyuho Lee, Euntae Kim. “SOLAR: A Stepwise Sleep Prediction Framework via Long-Term Anchoring and Refinement.” ICTC 2026 (C6-3 · 대상), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/C6-3.pdf)
14. Kyeongran Moon, Sujin Hyun. “Stress Prediction Using Personalized Pre-Sleep Lifelog Features.” ICTC 2026 (P5-7), 2026. [논문 원문](https://d2j16w31g89z0j.cloudfront.net/site/ictc2026/abs/P5-7.pdf)
15. Exist.io. “Exist — Track everything, understand your life.” [공식 서비스](https://exist.io/)
16. Bearable. “Bearable — Mood & Symptom Tracker.” [공식 서비스](https://bearable.app/)
17. Welltory. “Welltory — HRV Stress & Energy Monitor.” [공식 서비스](https://welltory.com/)
18. Samsung · Garmin. “Samsung Health.” [공식 안내](https://www.samsung.com/us/apps/samsung-health/) · “Garmin Body Battery.” [공식 기술 안내](https://www.garmin.com/en-US/garmin-technology/health-science/body-battery/)
19. Amazon. “Update on Amazon Halo.” 2023. [종료 공지](https://www.aboutamazon.com/news/devices/amazon-halo-discontinued)
