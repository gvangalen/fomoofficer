const { withPodfile } = require('@expo/config-plugins');

const marker = '    # Keep third-party pod targets compatible with the supported iOS SDK.';

module.exports = function withIosPodDeploymentTarget(config) {
  return withPodfile(config, (mod) => {
    if (mod.modResults.contents.includes(marker)) return mod;

    const anchor = '      :ccache_enabled => ccache_enabled?(podfile_properties),\n    )';
    if (!mod.modResults.contents.includes(anchor)) {
      throw new Error('Expo Podfile post_install hook changed; review iOS deployment target plugin.');
    }

    mod.modResults.contents = mod.modResults.contents.replace(anchor, `${anchor}\n${marker}\n    installer.pods_project.targets.each do |pod_target|\n      pod_target.build_configurations.each do |configuration|\n        current = configuration.build_settings['IPHONEOS_DEPLOYMENT_TARGET']\n        if current && Gem::Version.new(current) < Gem::Version.new('15.1')\n          configuration.build_settings['IPHONEOS_DEPLOYMENT_TARGET'] = '15.1'\n        end\n      end\n    end`);
    return mod;
  });
};
