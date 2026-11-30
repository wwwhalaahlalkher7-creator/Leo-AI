import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';

const Color _splashBackground = Color(0xFF070B1A);

/// Plays [LeoSplashScreen] once, then cross-fades into the app.
///
/// [builder] is only called after the splash has finished, so the heavy
/// chat page is not built underneath the animation.
class LeoSplashGate extends StatefulWidget {
  const LeoSplashGate({super.key, required this.builder});

  final WidgetBuilder builder;

  @override
  State<LeoSplashGate> createState() => _LeoSplashGateState();
}

class _LeoSplashGateState extends State<LeoSplashGate> {
  bool _finished = false;

  void _onFinished() {
    if (mounted && !_finished) {
      setState(() => _finished = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 450),
      switchInCurve: Curves.easeOut,
      switchOutCurve: Curves.easeIn,
      layoutBuilder: (current, previous) =>
          Stack(fit: StackFit.expand, children: [...previous, ?current]),
      child: _finished
          ? KeyedSubtree(
              key: const ValueKey('leo-home'),
              child: widget.builder(context),
            )
          : LeoSplashScreen(
              key: const ValueKey('leo-splash'),
              onFinished: _onFinished,
            ),
    );
  }
}

/// Brand splash: the Leo icon turns into a living ribbon. Its free end breaks
/// away from the knot, winds across the screen and writes "Leo" with the same
/// glowing ribbon, which then settles inside a glowing orbit.
///
/// Tap anywhere to skip. With "reduce motion" enabled it jumps straight to
/// the settled wordmark and holds it briefly.
class LeoSplashScreen extends StatefulWidget {
  const LeoSplashScreen({
    super.key,
    required this.onFinished,
    this.duration = const Duration(milliseconds: 5600),
  });

  final VoidCallback onFinished;
  final Duration duration;

  @override
  State<LeoSplashScreen> createState() => _LeoSplashScreenState();
}

class _LeoSplashScreenState extends State<LeoSplashScreen>
    with SingleTickerProviderStateMixin {
  static const String _ribbonAsset = 'assets/brand/leo_ribbon.png';

  late final AnimationController _controller;
  bool _started = false;
  bool _finished = false;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(vsync: this, duration: widget.duration)
      ..addStatusListener((status) {
        if (status == AnimationStatus.completed) {
          _finish();
        }
      });
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) {
      return;
    }
    _started = true;
    if (MediaQuery.disableAnimationsOf(context)) {
      // Start from the settled wordmark and hold it for ~700 ms.
      _controller.duration = const Duration(milliseconds: 23334);
      _controller.value = 0.97;
    }
    _controller.forward();
  }

  void _finish() {
    if (_finished) {
      return;
    }
    _finished = true;
    widget.onFinished();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: _finish,
      child: Semantics(
        label: 'Leo',
        // Material gives Text a proper DefaultTextStyle; without an ancestor
        // Flutter paints the yellow double underline under every Text.
        child: Material(
          type: MaterialType.transparency,
          child: DecoratedBox(
            decoration: const BoxDecoration(color: _splashBackground),
            child: AnimatedBuilder(
              animation: _controller,
              builder: (context, _) => _buildFrame(_controller.value),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildFrame(double t) {
    final geo = _RibbonGeometry.instance;

    // 1) The real icon breathes, then hands over to a live ribbon of the same
    //    colours (a short cross-fade with a soft blur hides the swap).
    final breathe = _seg(t, 0.00, 0.12, Curves.easeInOut);
    final swap = _seg(t, 0.10, 0.22, Curves.easeInOut);
    final iconOpacity = 1 - swap;
    final iconScale = (0.96 + 0.04 * breathe) * (1 + 0.04 * swap);
    final iconBlur = 6 * swap;

    // 2) The ribbon's free end breaks away from the knot, winds across the
    //    screen and writes L-e-o, while its tail is pulled out of the knot.
    final headProgress = _seg(t, 0.26, 0.84, Curves.easeInOutCubic);
    final tailProgress = _seg(t, 0.34, 0.86, Curves.easeInOutCubic);
    final head =
        geo.loopLength + (geo.totalLength - geo.loopLength) * headProgress;
    final tail = geo.loopLength * tailProgress;

    // 3) Once written, the twist relaxes and the sheen settles.
    final settle = _seg(t, 0.84, 0.97);
    final twist = 0.8 - 0.5 * settle;
    final maxWidth = 20 - 5 * settle;
    final phase = -8.0 * t * (1 - settle);

    // 4) Orbit, horizon glow and tagline.
    final orbit = _seg(t, 0.80, 0.97, Curves.easeInOut);
    final orbitOpacity = _seg(t, 0.80, 0.88) * (1 - 0.35 * _seg(t, 0.97, 1.0));
    final bloom = _seg(t, 0.30, 0.70);
    final tagline = _seg(t, 0.88, 1.0);

    return Stack(
      fit: StackFit.expand,
      children: [
        CustomPaint(
          painter: _CosmosPainter(t: t, bloom: bloom),
        ),
        Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              FittedBox(
                fit: BoxFit.scaleDown,
                child: SizedBox(
                  width: _RibbonGeometry.width,
                  height: 260,
                  child: Stack(
                    alignment: Alignment.center,
                    clipBehavior: Clip.none,
                    children: [
                      Positioned.fill(
                        child: CustomPaint(
                          painter: _OrbitPainter(
                            progress: orbit,
                            opacity: orbitOpacity,
                          ),
                        ),
                      ),
                      if (iconOpacity > 0.001)
                        Opacity(
                          opacity: iconOpacity,
                          child: Transform.scale(
                            scale: iconScale,
                            child: _blurred(
                              iconBlur,
                              Image.asset(
                                _ribbonAsset,
                                width: 150,
                                height: 150,
                                filterQuality: FilterQuality.high,
                                errorBuilder: (_, _, _) =>
                                    const SizedBox(width: 150, height: 150),
                              ),
                            ),
                          ),
                        ),
                      ExcludeSemantics(
                        child: CustomPaint(
                          size: const Size(
                            _RibbonGeometry.width,
                            _RibbonGeometry.height,
                          ),
                          painter: _RibbonPainter(
                            tail: tail,
                            head: head,
                            twist: twist,
                            maxWidth: maxWidth,
                            phase: phase,
                            opacity: swap,
                            settle: settle,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Opacity(
                opacity: tagline,
                child: Transform.translate(
                  offset: Offset(0, (1 - tagline) * 10),
                  child: const Text(
                    'مساعدك الشخصي المحلي',
                    style: TextStyle(
                      fontSize: 15,
                      letterSpacing: 0.4,
                      color: Color(0xFF9FB0CC),
                      decoration: TextDecoration.none,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

double _seg(
  double t,
  double begin,
  double end, [
  Curve curve = Curves.easeOutCubic,
]) {
  final x = ((t - begin) / (end - begin)).clamp(0.0, 1.0).toDouble();
  return curve.transform(x);
}

Widget _blurred(double sigma, Widget child) {
  if (sigma < 0.2) {
    return child;
  }
  return ImageFiltered(
    imageFilter: ui.ImageFilter.blur(sigmaX: sigma, sigmaY: sigma),
    child: child,
  );
}

class _Star {
  const _Star(this.x, this.y, this.radius, this.phase);

  final double x;
  final double y;
  final double radius;
  final double phase;
}

/// Night-sky backdrop: soft vignette, twinkling stars and a horizon glow.
class _CosmosPainter extends CustomPainter {
  const _CosmosPainter({required this.t, required this.bloom});

  final double t;
  final double bloom;

  static final List<_Star> _stars = _buildStars();

  static List<_Star> _buildStars() {
    final random = math.Random(11);
    return List<_Star>.generate(
      46,
      (_) => _Star(
        random.nextDouble(),
        random.nextDouble(),
        0.6 + random.nextDouble() * 1.2,
        random.nextDouble() * math.pi * 2,
      ),
    );
  }

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = const RadialGradient(
          center: Alignment(0, -0.15),
          radius: 1.0,
          colors: [Color(0xFF0E1736), _splashBackground],
        ).createShader(rect),
    );

    final starPaint = Paint();
    for (final star in _stars) {
      final twinkle = 0.5 + 0.5 * math.sin(t * math.pi * 6 + star.phase);
      starPaint.color = Colors.white.withValues(alpha: 0.10 + 0.45 * twinkle);
      canvas.drawCircle(
        Offset(star.x * size.width, star.y * size.height),
        star.radius,
        starPaint,
      );
    }

    if (bloom > 0.001) {
      final glowRect = Rect.fromCenter(
        center: Offset(size.width / 2, size.height * 1.02),
        width: size.width * 1.7,
        height: size.height * 0.5,
      );
      canvas.drawOval(
        glowRect,
        Paint()
          ..shader = RadialGradient(
            colors: [
              const Color(0xFF5B8CFF).withValues(alpha: 0.55 * bloom),
              const Color(0xFF7A5BFF).withValues(alpha: 0.18 * bloom),
              const Color(0x007A5BFF),
            ],
            stops: const [0.0, 0.5, 1.0],
          ).createShader(glowRect),
      );
    }
  }

  @override
  bool shouldRepaint(_CosmosPainter oldDelegate) =>
      oldDelegate.t != t || oldDelegate.bloom != bloom;
}

/// Glowing orbit that sweeps around the wordmark.
class _OrbitPainter extends CustomPainter {
  const _OrbitPainter({required this.progress, required this.opacity});

  final double progress;
  final double opacity;

  @override
  void paint(Canvas canvas, Size size) {
    if (opacity <= 0.001 || progress <= 0.001) {
      return;
    }
    canvas.save();
    canvas.translate(size.width / 2, size.height / 2);
    canvas.rotate(-0.16);

    final rect = Rect.fromCenter(
      center: Offset.zero,
      width: size.width * 0.98,
      height: size.height * 0.66,
    );
    const start = -math.pi * 0.9;
    final sweep = math.pi * 2 * progress;
    final shader = const SweepGradient(
      colors: [
        Color(0x006B8CFF),
        Color(0xFF4FA8FF),
        Color(0xFF9A7BFF),
        Color(0xFFFFA83D),
        Color(0x00FFA83D),
      ],
      stops: [0.0, 0.3, 0.6, 0.85, 1.0],
      transform: GradientRotation(start),
    ).createShader(rect);

    canvas.saveLayer(
      rect.inflate(24),
      Paint()..color = Color.fromRGBO(255, 255, 255, opacity),
    );
    canvas.drawArc(
      rect,
      start,
      sweep,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 7
        ..shader = shader
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 6),
    );
    canvas.drawArc(
      rect,
      start,
      sweep,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.2
        ..strokeCap = StrokeCap.round
        ..shader = shader,
    );
    if (progress < 0.98) {
      final angle = start + sweep;
      final head = Offset(
        rect.width / 2 * math.cos(angle),
        rect.height / 2 * math.sin(angle),
      );
      canvas.drawCircle(
        head,
        5,
        Paint()
          ..color = const Color(0xAAFFE2B0)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 5),
      );
      canvas.drawCircle(head, 2.2, Paint()..color = Colors.white);
    }
    canvas.restore(); // saveLayer
    canvas.restore(); // translate/rotate
  }

  @override
  bool shouldRepaint(_OrbitPainter oldDelegate) =>
      oldDelegate.progress != progress || oldDelegate.opacity != opacity;
}

/// One continuous ribbon path: a knot (the Leo icon) whose free end leaves the
/// knot and writes the word "Leo" in a single stroke.
///
/// Sampled once into evenly spaced points + normals so that any stretch of the
/// ribbon, [tail]..[head] in path-length units, can be drawn cheaply.
class _RibbonGeometry {
  _RibbonGeometry._(
    this.points,
    this.normals,
    this.loopLength,
    this.totalLength,
  );

  static const double width = 340;
  static const double height = 200;
  static const double step = 1.5;

  static final _RibbonGeometry instance = _build();

  final List<Offset> points;
  final List<Offset> normals;

  /// Path length at which the knot ends and the word starts.
  final double loopLength;
  final double totalLength;

  static _RibbonGeometry _build() {
    const knotScale = 25.0;
    const t0 = 5.3564;
    const knotSteps = 160;

    // Trefoil-style knot, centred in the design space.
    Offset knot(double t) => Offset(
      (math.sin(t) + 2 * math.sin(2 * t)) * knotScale + 170,
      (math.cos(t) - 2 * math.cos(2 * t) + 0.46875) * knotScale + 100,
    );

    final path = Path();
    final start = knot(t0);
    path.moveTo(start.dx, start.dy);
    var loopLength = 0.0;
    var previous = start;
    for (var i = 1; i <= knotSteps; i++) {
      final p = knot(t0 + math.pi * 2 * i / knotSteps);
      loopLength += (p - previous).distance;
      previous = p;
      path.lineTo(p.dx, p.dy);
    }

    // Leave the knot along its own direction of travel.
    var tx = math.cos(t0) + 4 * math.cos(2 * t0);
    var ty = -math.sin(t0) + 4 * math.sin(2 * t0);
    final tl = math.sqrt(tx * tx + ty * ty);
    tx /= tl;
    ty /= tl;
    final exit = start;

    // L (cursive loop + stem + foot), e, o - one unbroken stroke.
    path
      ..cubicTo(exit.dx + tx * 50, exit.dy + ty * 50, 100, 46, 80, 46)
      ..cubicTo(60, 44, 58, 90, 60, 130)
      ..cubicTo(62, 150, 84, 147, 120, 146)
      ..cubicTo(130, 146, 132, 122, 142, 116)
      ..lineTo(200, 116)
      ..cubicTo(200, 94, 184, 82, 166, 82)
      ..cubicTo(146, 82, 132, 96, 132, 116)
      ..cubicTo(132, 134, 146, 146, 166, 146)
      ..cubicTo(180, 146, 192, 140, 200, 130)
      ..cubicTo(208, 122, 212, 118, 222, 116)
      ..cubicTo(222, 99, 236, 86, 254, 86)
      ..cubicTo(272, 86, 286, 99, 286, 116)
      ..cubicTo(286, 133, 272, 146, 254, 146)
      ..cubicTo(236, 146, 222, 133, 222, 116);

    final metric = path.computeMetrics().first;
    final total = metric.length;
    final count = (total / step).floor() + 1;
    final points = <Offset>[];
    final normals = <Offset>[];
    for (var i = 0; i < count; i++) {
      final tangent = metric.getTangentForOffset(i * step);
      if (tangent == null) {
        continue;
      }
      points.add(tangent.position);
      normals.add(Offset(-tangent.vector.dy, tangent.vector.dx));
    }
    return _RibbonGeometry._(points, normals, loopLength, total);
  }
}

Color _ribbonColor(double x, double light, double alpha) {
  const stops = <double>[0.0, 0.5, 1.0];
  const colors = <List<double>>[
    [92, 200, 255],
    [150, 120, 255],
    [255, 179, 71],
  ];
  final u = ((x - 50) / 230).clamp(0.0, 1.0).toDouble();
  final k = u <= stops[1] ? 0 : 1;
  final f = (u - stops[k]) / (stops[k + 1] - stops[k]);
  int channel(int i) {
    final v = colors[k][i] + (colors[k + 1][i] - colors[k][i]) * f;
    final r = (v * light).round();
    return r < 0 ? 0 : (r > 255 ? 255 : r);
  }

  return Color.fromARGB(
    (alpha.clamp(0.0, 1.0) * 255).round(),
    channel(0),
    channel(1),
    channel(2),
  );
}

/// Draws a twisting, glowing ribbon over the stretch [tail]..[head] of the
/// ribbon path. The same blue -> violet -> orange gradient and soft glow as the
/// app icon; the width pinches where the ribbon turns edge-on.
class _RibbonPainter extends CustomPainter {
  const _RibbonPainter({
    required this.tail,
    required this.head,
    required this.twist,
    required this.maxWidth,
    required this.phase,
    required this.opacity,
    required this.settle,
  });

  final double tail;
  final double head;
  final double twist;
  final double maxWidth;
  final double phase;
  final double opacity;
  final double settle;

  static const double _twistRate = math.pi * 2 / 85;

  @override
  void paint(Canvas canvas, Size size) {
    if (opacity <= 0.001) {
      return;
    }
    final geo = _RibbonGeometry.instance;
    final last = geo.points.length - 1;
    final i0 = math.max(
      0,
      math.min(last, (tail / _RibbonGeometry.step).ceil()),
    );
    final i1 = math.max(
      0,
      math.min(last, (head / _RibbonGeometry.step).floor()),
    );
    if (i1 - i0 < 2) {
      return;
    }

    final positions = <Offset>[];
    final colors = <Color>[];
    final edgePositions = <Offset>[];
    final edgeColors = <Color>[];
    for (var i = i0; i <= i1; i++) {
      final s = i * _RibbonGeometry.step;
      final c = math.cos(s * _twistRate + phase);
      final wf = math.max((1 - twist) + twist * c.abs(), 0.14);
      final taper = math.min(
        ((s - tail) / 14).clamp(0.0, 1.0).toDouble(),
        ((head - s) / 8).clamp(0.0, 1.0).toDouble(),
      );
      final w = maxWidth * wf * (0.3 + 0.7 * taper);
      final p = geo.points[i];
      final n = geo.normals[i];
      final light = 0.8 + 0.2 * c;
      final color = _ribbonColor(p.dx, light, opacity * (0.2 + 0.8 * taper));
      positions
        ..add(p + n * (w / 2))
        ..add(p - n * (w / 2));
      colors
        ..add(color)
        ..add(color);

      // Glossy edge, brightest while the ribbon faces the viewer.
      final sheen = opacity * taper * (0.15 + 0.3 * math.max(c, 0.0));
      final edge = Color.fromRGBO(255, 255, 255, sheen);
      edgePositions
        ..add(p + n * (w * 0.5))
        ..add(p + n * (w * 0.22));
      edgeColors
        ..add(edge)
        ..add(edge);
    }

    final scale = math.min(
      size.width / _RibbonGeometry.width,
      size.height / _RibbonGeometry.height,
    );
    canvas.save();
    canvas.translate(
      (size.width - _RibbonGeometry.width * scale) / 2,
      (size.height - _RibbonGeometry.height * scale) / 2,
    );
    canvas.scale(scale);

    final body = ui.Vertices(
      ui.VertexMode.triangleStrip,
      positions,
      colors: colors,
    );
    final edge = ui.Vertices(
      ui.VertexMode.triangleStrip,
      edgePositions,
      colors: edgeColors,
    );

    // Soft glow under the ribbon.
    final sigma = 9 - 4 * settle;
    canvas.saveLayer(
      const Rect.fromLTWH(-60, -60, 460, 320),
      Paint()
        ..imageFilter = ui.ImageFilter.blur(sigmaX: sigma, sigmaY: sigma)
        ..color = const Color(0xB3FFFFFF),
    );
    canvas.drawVertices(body, BlendMode.srcOver, Paint());
    canvas.restore();

    canvas.drawVertices(body, BlendMode.srcOver, Paint());
    canvas.drawVertices(edge, BlendMode.srcOver, Paint());
    body.dispose();
    edge.dispose();

    // Bright tip while the ribbon is still travelling.
    if (head < geo.totalLength - 2) {
      final tip = geo.points[i1];
      canvas.drawCircle(
        tip,
        12,
        Paint()
          ..color = Color.fromRGBO(255, 226, 176, 0.65 * opacity)
          ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 9),
      );
      canvas.drawCircle(
        tip,
        3.5,
        Paint()..color = Color.fromRGBO(255, 255, 255, opacity),
      );
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(_RibbonPainter old) =>
      old.tail != tail ||
      old.head != head ||
      old.twist != twist ||
      old.maxWidth != maxWidth ||
      old.phase != phase ||
      old.opacity != opacity ||
      old.settle != settle;
}
