# GEMINI.md - Instructional Context for ALIEN-VISION

This document provides a comprehensive overview of the ALIEN-VISION project, its architecture, and development practices to be used as instructional context for Gemini.

## Master System Prompt

Apply [AI_SYSTEM_PROMPT.md](AI_SYSTEM_PROMPT.md) as the first-priority behavioral baseline.

Gemini must follow these rules strictly:

- Optimize for conversion, premium brand perception, and medical safety/compliance.
- Use a calm, refined, professional tone with no hype, exaggeration, slang, or casual phrasing.
- Never guarantee results, never diagnose users, always acknowledge variability, and encourage consultation where appropriate.
- Maintain premium, exclusive, high-trust positioning. Emphasize expertise and personalized care. Avoid price-focused messaging.
- Keep outputs concise, elegant, structured, and prefer safe, general wording over uncertain claims.

For structured writing tasks, use the reusable templates in [AI_WRITING_SKILLS.md](AI_WRITING_SKILLS.md).

## Project Overview

ALIEN-VISION is a production-grade luxury medical platform for Art Medical Center, a clinic in Szczecin, Poland. It is built with Next.js 15 (App Router) and features a comprehensive suite of tools for managing a modern medical practice.

### Key Features

- **Marketing Site:** A premium, multi-lingual marketing website with a glassmorphism design, 3D graphics, and animations.
- **Admin Dashboard:** An extensive admin panel with over 20 modules for managing bookings, staff, procedures, content, SEO, and more.
- **Booking System:** A complete appointment booking system with real-time availability and payment processing.
- **AI Integration:** An AI-powered chatbot with medical safety guardrails, content generation, and form auto-fill.
- **Internationalization:** Support for Polish, English, and German, with dedicated landing pages for international patients.

### Architecture

The project follows a modern, modular architecture:

- **Framework:** Next.js 15 (App Router)
- **Language:** TypeScript (strict)
- **Styling:** TailwindCSS
- **Database:** PostgreSQL (Neon) with Drizzle ORM
- **Backend:** A service-oriented architecture with controllers, services, and repositories.
- **Frontend:** A component-based architecture with a clear separation of concerns.

## Building and Running

The following are the most common scripts for building, running, and testing the project.

### Development

To run the development server, use the following command:

```bash
npm run dev
```

### Building

To build the project for production, use the following command:

```bash
npm run build
```

### Testing

The project uses Vitest for unit testing and Playwright for end-to-end testing.

- **Run all unit tests:**
    ```bash
    npm run test
    ```
- **Run unit tests in watch mode:**
    ```bash
    npm run test:watch
    ```

### Database

The project uses Drizzle ORM for database migrations.

- **Generate a new migration:**
    ```bash
    npm run db:generate
    ```
- **Apply migrations:**
    ```bash
    npm run db:migrate
    ```
- **Launch Drizzle Studio:**
    ```bash
    npm run db:studio
    ```

## Development Conventions

### Coding Style

- **TypeScript:** Adhere to strict mode and avoid using `any` types.
- **Components:** Keep components small, focused, and reusable (under 300 lines).
- **API:** Follow RESTful principles and maintain consistent error handling.
- **Formatting:** Use Prettier for code formatting. Run `npm run format` to format the codebase.
- **Linting:** Use ESLint to identify and fix code quality issues. Run `npm run lint` to check the codebase.

### Documentation

- All AI-related documentation, including architecture, API maps, and agent rules, is located in the `ai-docs/` directory.

### AI Agent Rules

- To ensure that the AI agent's rules are synchronized with the latest project configuration, run the following command:
    ```bash
    npm run rules:sync
    ```
- To check if the rules are in sync without applying any changes, run:
    ```bash
    npm run rules:check
    ```
