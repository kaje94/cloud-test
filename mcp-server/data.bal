// In-memory data for one demo employee. Tickets created through create_ticket live until restart.

isolated Ticket[] tickets = [
    {
        id: "IT-1041",
        title: "Laptop battery drains in two hours",
        description: "MacBook Pro battery goes from full to empty in about two hours since last week.",
        status: "in-progress",
        priority: "medium",
        category: "hardware",
        createdAt: "2026-12-01T09:12:00Z",
        assignedTo: "sam.lee"
    },
    {
        id: "IT-1057",
        title: "Cannot access the finance shared drive",
        description: "Getting 'access denied' on \\\\files\\finance since my team change.",
        status: "open",
        priority: "high",
        category: "access",
        createdAt: "2026-12-07T14:30:00Z",
        assignedTo: ()
    },
    {
        id: "IT-0988",
        title: "Request a second monitor",
        description: "Need a 27 inch monitor for the new desk on floor 3.",
        status: "resolved",
        priority: "low",
        category: "hardware",
        createdAt: "2026-11-18T11:00:00Z",
        assignedTo: "sam.lee"
    }
];

isolated int nextTicketNumber = 1058;

final Outage[] & readonly outages = [
    {
        'service: "VPN",
        status: "degraded",
        summary: "VPN connections from the EU gateway drop every few minutes.",
        since: "2026-12-09T07:45:00Z",
        workaround: "Connect through the US gateway (vpn-us.example.com) until it is fixed."
    },
    {
        'service: "Email",
        status: "operational",
        summary: "Earlier delivery delays are resolved.",
        since: "2026-12-08T16:10:00Z",
        workaround: ()
    }
];
