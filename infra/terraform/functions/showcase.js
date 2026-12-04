// Viewer-request function: the showcase hostname opens on the projects page.
function handler(event) {
  var request = event.request;
  var uri = request.uri;
  var home = '/projects/index.html';
  if (uri === '/projects' || uri === '/projects/') {
    request.uri = home;
  } else if (request.headers.host.value === '${showcase_domain}' && (uri === '/' || uri === '/index.html')) {
    request.uri = home;
  }
  return request;
}
