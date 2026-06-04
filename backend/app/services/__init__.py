# Marks "services" as a package. "services" hold the BUSINESS LOGIC.
# Routers stay thin and call into these. This separation keeps logic
# testable without spinning up the web server.
