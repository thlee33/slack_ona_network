# Slack ONA & Communication Responsiveness Web Presentation

슬랙 데이터 기반 조직 네트워크 분석(ONA) 및 소통 응답성 분석 및 대시보드를 생성할 수 있는 파이썬 코드입니다.  
슬랙에서 선택한 프로젝트를 내보내가하여 다운로드받은 압축파일을 가지고 분석할 수 있습니다.  
  
![사용자별 응답시간](capture/slide1.png)  
  
![사용자간 관계망](capture/slide2.png)  
  
![중심성 지표 분석](capture/slide3.png)  
  
![개선방안](capture/slide4.png)  
  
  
## 🔒 개인정보 보호 (Anonymization Policy)
본 프로젝트 결과물에는 실명을 고유 별명으로 치환하여 개인정보가 포함되지 않도록 합니다. 

---

## 📂 HTML 파일 구성
- `index.html`: 메인 4-Slide 웹 발표자료 (GitHub Pages 기본 진입점)
- `slack_ona_network.html`: PyVis 기반 인터랙티브 ONA 관계망 시각화 (iframe 탑재)
- `analysis_summary.json`: 무기명 ONA 지표 및 최초 응답시간(FRT) 요약 데이터


## Slack ONA Data Processing Source Code

슬랙 내보내기(Export) Zip 파일 파싱, 익명화 별명 자동 매핑, ONA 네트워크 지표 계산 및 PyVis HTML 생성을 수행하는 파이썬 소스 코드 모듈입니다.

### 📄 파이썬 스크립트 구성
1. `run_ona_analysis.py`:
   - 슬랙 Zip 압축 해제 및 `users.json`, `channels.json`, 메시지 파싱
   - 실명 1:1 고유 별명(익명화) 변환
   - NetworkX 중심성 지표 (In-Degree, Out-Degree, Betweenness, PageRank) 계산
   - 최초 응답시간 (FRT, First Response Time) 산출
   - PyVis 인터랙티브 네트워크 시각화 HTML (`slack_ona_network.html`) 및 요약 JSON 생성

2. `slack_ona_analyzer.py`:
   - 기본 Slack Export 데이터 로드 및 ONA 지표 계산 핵심 유틸리티 함수 모듈

### 🚀 실행 방법
```bash
# 1. 필수 라이브러리 설치
pip install pandas networkx pyvis matplotlib

# 2. 분석 및 HTML 생성 스크립트 실행
python run_ona_analysis.py
```
