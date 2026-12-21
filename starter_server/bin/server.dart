import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:mcp_server/mcp_server.dart';

import 'serve_bundle.dart';

/// starter_server — booster pump 3 of a waterworks.
///
/// A fitter who has turned the selector to Off and put a hand in the pump
/// must not be overruled by a start sent from a screen. So the motor
/// starter itself obeys its panel selector. In Off every remote start is
/// refused and the motor stops. In Hand it runs and a remote stop is
/// refused. In Auto it follows remote commands, and turning the selector to
/// Auto never starts the motor by itself. The screen shows the starter's
/// own answers. The starter is `../hoac/hoac`, a C stand-in — there is no
/// hardware. The selector buttons stand in for a hand on the panel.
void main(List<String> args) async {
  // Relative paths below are the server folder's, wherever the server is started from.
  Directory.current = File.fromUri(Platform.script).parent.parent;
  const config = McpServerConfig(
    name: 'Hand Off Auto',
    version: '1.0.0',
    capabilities: ServerCapabilities(
      tools: ToolsCapability(listChanged: true),
      resources: ResourcesCapability(listChanged: true, subscribe: true),
    ),
  );
  final server = McpServer.createServer(config);
  final starter = StarterServer(server)..register();
  registerBundleUi(server, '../hand_off_auto.mbd');
  final transport = McpServer.createStdioTransport().get();
  server.connect(transport);
  await starter.start('../hoac/hoac');
  // A stdio server lives as long as its client: when the client closes
  // the connection, the process ends with it.
  await transport.onClose;
  exit(0);
}

class StarterServer {
  StarterServer(this.server);

  final Server server;

  static const _uri = 'waterworks://booster/3';

  late Process _proc;
  var _seen = false;
  var _selector = 'off';
  var _running = false;

  /// Reports seen with the motor running and the selector in Off. The starter never makes one.
  var _runningInOff = 0;
  final _log = <String>[];

  Future<void> start(String path) async {
    _proc = await Process.start(path, const []);
    _proc.stdout.transform(utf8.decoder).transform(const LineSplitter()).listen((line) {
      final m = jsonDecode(line) as Map;
      if (m.containsKey('event')) {
        _log.add('starter: ${m['event']}');
      } else {
        _seen = true;
        _selector = m['sel'] as String;
        _running = m['run'] == 1;
        if (_running && _selector == 'off') _runningInOff++;
      }
      server.notifyResourceUpdated(_uri);
    });
  }

  Map<String, Object> state() => {
        'status': !_seen ? 'waiting for the starter' : (_running ? 'RUNNING' : 'stopped'),
        'selector': !_seen ? '' : 'selector at the panel: ${_selector.toUpperCase()}',
        'locked': _seen && _selector == 'off',
        'never': 'reports with the motor running and the selector in OFF: $_runningInOff',
        'log': [for (final l in _log.length > 7 ? _log.sublist(_log.length - 7) : _log) {'line': l}],
        'source': 'C stand-in motor starter with its selector, no hardware',
      };

  void register() {
    server.addResource(
      uri: _uri,
      name: 'Booster pump 3',
      description: 'The starter, its selector and its log',
      mimeType: 'application/json',
      handler: (uri, params) async => ReadResourceResult(contents: [
        ResourceContentInfo(uri: _uri, mimeType: 'application/json', text: jsonEncode(state())),
      ]),
    );
    void tool(String name, String description, String line) {
      server.addTool(
        name: name,
        description: description,
        inputSchema: const {'type': 'object', 'properties': {}},
        handler: (args) async {
          if (line.isNotEmpty) _proc.stdin.writeln(line);
          return CallToolResult(content: [TextContent(text: jsonEncode(state()))]);
        },
      );
    }

    tool('ha.state', 'The starter, as the resource shows it', '');
    tool('ha.start', 'Remote start', 'start');
    tool('ha.stop', 'Remote stop', 'stop');
    tool('ha.hand', 'Stand-in: the selector is turned to Hand', 'hand');
    tool('ha.off', 'Stand-in: the selector is turned to Off', 'off');
    tool('ha.auto', 'Stand-in: the selector is turned to Auto', 'auto');
  }
}
