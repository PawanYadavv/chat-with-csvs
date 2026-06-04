# Marks "api" as a package. "api" is the HTTP layer: it defines URL routes
# and translates between HTTP requests/responses and the service layer.
# Routers here stay THIN — they receive a request, call a service, return it.
