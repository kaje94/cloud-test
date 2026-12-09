import ballerina/mcp;
import ballerina/time;

configurable int port = 9090;

listener mcp:StreamableHttpListener helpdeskListener = check new (port);

@mcp:StreamableHttpServiceConfig {
    info: {
        name: "IT Helpdesk MCP Server",
        version: "0.1.0"
    },
    sessionMode: mcp:STATELESS,
    options: {
        instructions: "IT helpdesk tickets for the signed-in employee, and known service outages."
    }
}
service mcp:StreamableHttpService /mcp on helpdeskListener {

    # List the signed-in employee's IT tickets, newest first.
    #
    # + status - Optional filter: open, in-progress or resolved
    # + return - The employee's tickets with ID, title, status and priority
    remote function list_my_tickets(string? status = ()) returns TicketSummary[]|error {
        string? wanted = status is string ? status.trim().toLowerAscii() : ();
        if wanted is string && wanted != "" && !(wanted is TicketStatus) {
            return error("Status must be one of: open, in-progress, resolved");
        }
        lock {
            TicketSummary[] result = from Ticket t in tickets
                where wanted is () || wanted == "" || t.status == wanted
                order by t.createdAt descending
                select {id: t.id, title: t.title, status: t.status, priority: t.priority};
            return result.clone();
        }
    }

    # Get the full details of one ticket.
    #
    # + id - The ticket ID, such as "IT-1041"
    # + return - The ticket, or an error if the employee has no ticket with that ID
    remote function get_ticket(string id) returns Ticket|error {
        string wanted = id.trim().toUpperAscii();
        lock {
            foreach Ticket t in tickets {
                if t.id == wanted {
                    return t.clone();
                }
            }
        }
        return error(string `No ticket with ID ${wanted}`);
    }

    # Open a new IT ticket for the signed-in employee.
    #
    # + title - A short summary of the problem
    # + description - What happened, and what the employee already tried
    # + priority - low, medium or high. Use high only when the employee cannot work
    # + category - One of: hardware, software, access, network, other
    # + return - The created ticket
    remote function create_ticket(string title, string description, string priority = "medium",
            string category = "other") returns Ticket|error {
        string t = title.trim();
        if t == "" || t.length() > 120 {
            return error("The title must be 1 to 120 characters");
        }
        if description.length() > 2000 {
            return error("Keep the description under 2000 characters");
        }
        string p = priority.trim().toLowerAscii();
        if !(p is TicketPriority) {
            return error("Priority must be one of: low, medium, high");
        }
        string c = category.trim().toLowerAscii();
        if c !is "hardware"|"software"|"access"|"network"|"other" {
            return error("Category must be one of: hardware, software, access, network, other");
        }
        int number;
        lock {
            number = nextTicketNumber;
            nextTicketNumber += 1;
        }
        Ticket ticket = {
            id: string `IT-${number}`,
            title: t,
            description: description.trim(),
            status: "open",
            priority: p,
            category: c,
            createdAt: time:utcToString(time:utcNow()),
            assignedTo: ()
        };
        lock {
            tickets.push(ticket.clone());
        }
        return ticket;
    }

    # List known IT service outages and their workarounds. Check this before opening a ticket
    # about a service that is not working.
    #
    # + return - Each affected service with its status, summary and any workaround
    remote function list_known_outages() returns Outage[] {
        return outages;
    }
}
