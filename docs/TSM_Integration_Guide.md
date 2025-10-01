# TSM (Telegram Session Manager) Integration Guide

**CLASSIFICATION: TOP SECRET**

## 1. Introduction

This document provides instructions for integrating the Telegram Session Manager (TSM) with a custom Telegram client. The TSM is designed to provide a secure and robust environment for managing multiple Telegram sessions, with a strong emphasis on hardware-backed security and data protection.

This guide is intended for developers with experience in network programming, gRPC, and security best practices. Unauthorized access to or distribution of this document is strictly prohibited.

## 2. Architectural Overview

The TSM operates on a client-server model. The core TSM service runs as a daemon on the user's machine, managing session data and providing a gRPC API for clients to interact with.

-   **TSM Server**: The central component that manages all session data, encryption, and hardware security token interactions (e.g., YubiKey).
-   **gRPC API**: A high-performance, language-agnostic API for communicating with the TSM server. All client interactions must go through this API.
-   **Telegram Client**: Your custom Telegram client, which will act as a client to the TSM server.

## 3. Prerequisites

Before you begin, ensure you have the following:

-   A compiled and running instance of the TSM server.
-   Generated client certificates and keys, as described in the main `README.md`.
-   gRPC and Protocol Buffers toolchains for your development language.
-   A thorough understanding of the TSM's security model.

## 4. API Integration Steps

### 4.1. Establish a Secure Connection

All communication with the TSM server must be over a mutually authenticated TLS connection.

1.  **Load Certificates**: Your client must load its signed certificate, private key, and the Certificate Authority (CA) certificate.
2.  **Create a Secure Channel**: Use your gRPC client library to establish a secure channel to the TSM server's gRPC endpoint (e.g., `localhost:50051`).

**Python Example:**

```python
import grpc
import tsm_pb2
import tsm_pb2_grpc

# Load credentials from files
with open('client.key', 'rb') as f:
    private_key = f.read()
with open('client.crt', 'rb') as f:
    certificate_chain = f.read()
with open('ca.crt', 'rb') as f:
    root_certificates = f.read()

# Create credentials
credentials = grpc.ssl_channel_credentials(
    root_certificates=root_certificates,
    private_key=private_key,
    certificate_chain=certificate_chain
)

# Create a secure channel
channel = grpc.secure_channel('localhost:50051', credentials)
stub = tsm_pb2_grpc.TSMStub(channel)
```

### 4.2. Session Management

The following are the primary gRPC endpoints for session management:

-   `ListSessions()`: Retrieves a list of all available sessions, including their metadata.
-   `SwitchSession(session_name)`: Switches the active Telegram session to the specified session.
-   `BackupSession(notes, tags)`: Creates a backup of the current active session.
-   `ReportSession(session_names, reason, reporter)`: Reports one or more sessions for administrative review.

**Workflow for a typical client application:**

1.  On startup, call `ListSessions()` to get a list of available sessions.
2.  Display the list to the user, allowing them to select a session.
3.  Call `SwitchSession()` with the user's selection.
4.  Launch the Telegram client process, pointing it to the TSM-managed `tdata` directory.

### 4.3. Handling YubiKey Authentication

For operations that require hardware authentication (e.g., switching to a highly sensitive session), the TSM server may require a YubiKey touch.

-   Your client should be prepared to handle gRPC error codes indicating that a YubiKey action is required.
-   Display a message to the user, instructing them to touch their YubiKey.
-   Implement a retry mechanism with a reasonable timeout.

## 5. Security Considerations

-   **Certificate Management**: Private keys for client certificates must be stored securely and should not be hardcoded in your application. Use the platform's secure storage (e.g., Keychain on macOS, Credential Manager on Windows).
-   **Error Handling**: The TSM server will return specific gRPC status codes for security-related failures (e.g., `PERMISSION_DENIED`, `UNAUTHENTICATED`). Your client must handle these gracefully and avoid leaking sensitive information in error messages.
-   **Input Validation**: All user-provided input (e.g., session names, notes) should be validated and sanitized before being sent to the TSM server to prevent injection attacks.

## 6. Example Integration Flow

1.  **Client Starts**: The Telegram client application starts.
2.  **Connect to TSM**: The client establishes a secure gRPC connection to the TSM server.
3.  **List Sessions**: The client calls `ListSessions()` and displays the available sessions to the user.
4.  **User Selects Session**: The user selects a session to use.
5.  **Switch Session**: The client calls `SwitchSession()` with the selected session name.
6.  **Launch Telegram**: Once the session is successfully switched, the client launches the main Telegram component.

This guide provides a high-level overview of the integration process. For detailed information about the gRPC service definitions, refer to the `.proto` files in the TSM source code.