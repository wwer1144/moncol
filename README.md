# 몬컬 도감 체크

메이플스토리 몬스터 컬렉션 도감·공략 사이트 — https://moncol-dogam.web.app
(빌드 없는 정적 사이트 + Firebase 구글 로그인·Firestore, 프로젝트 `moncol-dogam`)

## 배포
```
firebase deploy --only hosting,firestore
```

## 로컬에서 보기
```
python -m http.server 8000
```
→ http://localhost:8000

## 몬스터 추가
`data/monsters.json`에 새 id(e52, b81…)로 추가. **기존 id는 절대 바꾸지 말 것.**

## 예전 기록 옮기기
로그인 → **가져오기** → `data/progress-export.json`

지금은 엘리트·보스만 남김: build_data.py 뒤에 tools/filter_bosses.py 적용.

## 데이터 다시 만들기
`tools/build_data.py` (공개 시트 + presentkey 사이트 + maplestory.io). `data/monsters.original.json`은 처음 만든 목록(기록 id 기준)이라 지우지 말 것.
