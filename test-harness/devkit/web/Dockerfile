# 프론트(Next.js) 이미지 — build context: test-harness/devkit/web
# dev 모드로 구동해 빌드 타임 프리렌더(백엔드 의존)를 피한다 — 테스트 하네스용.
FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

EXPOSE 3000
# 컨테이너 외부에서 접근 가능하도록 0.0.0.0 바인딩
CMD ["npx", "next", "dev", "-H", "0.0.0.0", "-p", "3000"]
