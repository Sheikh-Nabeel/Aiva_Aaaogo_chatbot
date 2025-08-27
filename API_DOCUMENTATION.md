# AIVA Chatbot API Documentation

## Overview
This API provides comprehensive user management and chatbot functionality with MongoDB integration. The system supports the full user schema with features like referrals, wallet management, driver location services, and more.

## Base URL
```
http://localhost:5000
```

## Authentication
Currently, the API does not require authentication for most endpoints. In production, you should implement proper authentication.

## Endpoints

### Chat Endpoints

#### POST /chat
Send a message to the AIVA chatbot.

**Request Body:**
```json
{
  "message": "What is my wallet balance?",
  "role": "customer",
  "phone": "+1234567890",
  "user_name": "John Doe"
}
```

**Response:**
```json
{
  "response": "Your current wallet balance is 150 AED.",
  "user_id": "user_+1234567890",
  "conversation_id": "conv_abc123"
}
```

### User Management Endpoints

#### GET /user/{user_id}
Get user information by user ID.

**Response:**
```json
{
  "user": {
    "_id": "507f1f77bcf86cd799439011",
    "username": "johndoe",
    "firstName": "John",
    "lastName": "Doe",
    "email": "john@example.com",
    "phoneNumber": "+1234567890",
    "role": "customer",
    "kycStatus": "approved",
    "wallet": {
      "balance": 150
    }
  }
}
```

#### GET /user/phone/{phone}
Get user by phone number.

#### GET /user/email/{email}
Get user by email address.

#### GET /user/username/{username}
Get user by username.

#### POST /user
Create a new user.

**Request Body:**
```json
{
  "phone": "+1234567890",
  "name": "John Doe",
  "email": "john@example.com",
  "role": "customer"
}
```

#### PUT /user/{user_id}/update
Update user information.

**Request Body:**
```json
{
  "firstName": "John",
  "lastName": "Doe Updated",
  "country": "UAE"
}
```

### Referral System Endpoints

#### GET /user/{user_id}/referrals?level={1-4}
Get user referrals by level.

**Query Parameters:**
- `level`: Referral level (1, 2, 3, or 4)

**Response:**
```json
{
  "referrals": [
    {
      "_id": "507f1f77bcf86cd799439012",
      "firstName": "Jane",
      "lastName": "Smith",
      "email": "jane@example.com",
      "role": "customer"
    }
  ],
  "level": 1,
  "count": 1
}
```

### Wallet Endpoints

#### GET /user/{user_id}/wallet
Get user wallet and MLM balance information.

**Response:**
```json
{
  "wallet_data": {
    "wallet": {
      "balance": 150
    },
    "mlmBalance": {
      "total": 500,
      "userTree": 200,
      "driverTree": 300
    }
  }
}
```

### Driver Location Endpoints

#### POST /drivers/nearby
Find drivers near a specific location.

**Request Body:**
```json
{
  "lat": 25.2048,
  "lng": 55.2708,
  "radius_km": 10
}
```

**Response:**
```json
{
  "drivers": [
    {
      "_id": "507f1f77bcf86cd799439013",
      "firstName": "Ahmed",
      "lastName": "Ali",
      "role": "driver",
      "isActive": true,
      "driverStatus": "available",
      "currentLocation": {
        "type": "Point",
        "coordinates": [55.2708, 25.2048]
      }
    }
  ],
  "count": 1,
  "radius_km": 10
}
```

### Chat History Endpoints

#### GET /chat/history/{user_id}?limit={number}
Get chat history for a user.

**Query Parameters:**
- `limit`: Number of messages to retrieve (default: 10)

**Response:**
```json
{
  "chat_history": [
    {
      "user_id": "user_+1234567890",
      "message": "What is my balance?",
      "response": "Your current wallet balance is 150 AED.",
      "timestamp": "2024-01-15T10:30:00Z"
    }
  ]
}
```

### Admin Endpoints

#### GET /users
List all users (limited to 100 for performance).

**Response:**
```json
{
  "users": [...],
  "count": 50
}
```

### Health Check

#### GET /health
Check if the API is running.

**Response:**
```json
{
  "status": "ok"
}
```

## Supported Chat Intents

The chatbot can understand and respond to various user queries:

### Wallet Balance
- "What is my wallet balance?"
- "Show me my money"
- "How much funds do I have?"

### Monthly Earnings
- "What are my monthly earnings?"
- "How much did I earn this month?"
- "Show my income"

### Booking Status
- "What is my booking status?"
- "Show my latest ride"
- "Check my order status"

### Profile Information
- "Show my profile"
- "What are my account details?"
- "Check my KYC status"

### Referral Information
- "Show my referrals"
- "What is my sponsor ID?"
- "How many people did I refer?"

## Error Responses

All endpoints return appropriate HTTP status codes:

- `200`: Success
- `400`: Bad Request (missing required fields)
- `404`: Not Found (user/resource not found)
- `500`: Internal Server Error

**Error Response Format:**
```json
{
  "error": "Error description"
}
```

## Database Schema Support

The API fully supports the comprehensive user schema including:

- User authentication fields (username, email, phone, password)
- Personal information (firstName, lastName, gender, country)
- KYC verification (kycLevel, kycStatus, document images)
- Referral system (4-level MLM structure)
- Wallet and MLM balance tracking
- Driver-specific fields (location, status, vehicle assignment)
- Game points and rewards
- Service assignments and preferences

## Usage Examples

### Testing with cURL

```bash
# Send a chat message
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is my balance?", "phone": "+1234567890", "role": "customer"}'

# Get user by phone
curl http://localhost:5000/user/phone/+1234567890

# Find nearby drivers
curl -X POST http://localhost:5000/drivers/nearby \
  -H "Content-Type: application/json" \
  -d '{"lat": 25.2048, "lng": 55.2708, "radius_km": 5}'
```

### Testing with Postman

Import the provided `postman_collection.json` file for pre-configured API requests.

## Notes

- All timestamps use UTC format
- Phone numbers should include country codes
- Sensitive fields (password, OTP) are excluded from API responses
- Geographic queries require proper 2dsphere indexes on location fields
- The system automatically creates users if they don't exist during chat interactions