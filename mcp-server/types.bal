public type TicketStatus "open"|"in-progress"|"resolved";

public type TicketPriority "low"|"medium"|"high";

public type Ticket record {|
    string id;
    string title;
    string description;
    TicketStatus status;
    TicketPriority priority;
    string category;
    string createdAt;
    string? assignedTo;
|};

public type TicketSummary record {|
    string id;
    string title;
    TicketStatus status;
    TicketPriority priority;
|};

public type Outage record {|
    string 'service;
    string status;
    string summary;
    string since;
    string? workaround;
|};
